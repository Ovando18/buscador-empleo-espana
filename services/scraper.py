"""
Capa 1 — Búsqueda directa agregada.

Fuentes:
  * python-jobspy -> Indeed España, LinkedIn y Glassdoor (country_indeed='Spain')
  * APIs públicas abiertas -> Remotive (remoto) y Arbeitnow (Europa / remoto), filtradas para España / remoto

Cada fuente se ejecuta en un hilo independiente con timeout, de modo que el fallo
o la lentitud de un portal nunca bloquea al resto. Los resultados se normalizan
en un único DataFrame y se cachean 30 minutos con st.cache_data.
"""

from __future__ import annotations

import hashlib
import logging
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
import streamlit as st
from bs4 import BeautifulSoup

from data.job_categories import (
    JOB_AREAS,
    TITULO_QUERY_TERMS,
    VISADO_QUERY_TERMS,
    VISADO_TODOS,
    get_area_default_term,
)
from services.international_tagger import normalize, tag_dataframe

logger = logging.getLogger(__name__)

SITE_LABELS = {
    "indeed": "Indeed España",
    "linkedin": "LinkedIn",
    "glassdoor": "Glassdoor",
    "remotive": "Remotive (API)",
    "arbeitnow": "Arbeitnow (API)",
}

COLUMNS = [
    "ID", "Título", "Empresa", "Ubicación", "Salario", "Salario_Min", "Salario_Max", "Salario_Anual",
    "Modalidad", "Etiquetas_Internacionales", "Portal", "Fecha", "Enlace", "Descripción", "_job_type",
]

SOURCE_TIMEOUT = 75  # segundos máximos por fuente
HTTP_TIMEOUT = 15
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; BuscadorEmpleoEspana/1.0)"}

# Factores de anualización (bruto)
ANNUAL_FACTORS = {
    "yearly": 1, "year": 1, "annual": 1,
    "monthly": 12, "month": 12,
    "weekly": 52, "week": 52,
    "daily": 220, "day": 220,
    "hourly": 1760, "hour": 1760,
}

_SPAIN_HINTS = re.compile(
    r"spain|espana|madrid|barcelona|valencia|sevilla|malaga|bilbao|zaragoza|alicante|murcia|"
    r"palma|las palmas|tenerife|granada|cordoba|vigo|coruna|gijon|oviedo|valladolid|pamplona|"
    r"san sebastian|donostia|santander|elche|cadiz|almeria|castellon|girona|tarragona|lleida",
    re.IGNORECASE,
)
_REMOTE_OK_HINTS = re.compile(
    r"worldwide|anywhere|europe|emea|\beu\b|european union|cet|utc|gmt|spain|espana|portugal|global",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Construcción de la query
# ---------------------------------------------------------------------------
def build_search_term(keyword: str, area: str, visado: str = VISADO_TODOS, titulo: str | None = None,
                      boolean: bool = True) -> str:
    """
    Construye el término de búsqueda. Si se activa un filtro de visado/relocation
    (o de titulación), añade un bloque booleano: base ("visa sponsorship" OR "relocation" ...).
    """
    base = (keyword or "").strip() or get_area_default_term(area) or "empleo"
    if not boolean:
        return base
    extra: list[str] = []
    if visado and visado != VISADO_TODOS:
        extra += VISADO_QUERY_TERMS.get(visado, [])
    if titulo and titulo in TITULO_QUERY_TERMS:
        extra += TITULO_QUERY_TERMS[titulo]
    if not extra:
        return base
    ors = " OR ".join(f'"{t}"' if " " in t else t for t in dict.fromkeys(extra))
    return f"{base} ({ors})"


# ---------------------------------------------------------------------------
# Utilidades de salario
# ---------------------------------------------------------------------------
_NUM = r"(\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d+)?)\s*(k|mil)?"
RE_SALARY_RANGE = re.compile(_NUM + r"\s*(?:eur|euros)?\s*(?:-|a|to|y|hasta)\s*" + _NUM + r"\s*(?:eur|euros)\b", re.IGNORECASE)
RE_SALARY_SINGLE = re.compile(_NUM + r"\s*(?:eur|euros)\b\s*(?:brutos?\s*)?(?:/|al|por|per|a)?\s*(ano|year|mes|month|hora|hour|annual|anual|mensual)?", re.IGNORECASE)


def _to_number(raw: str, suffix: str | None) -> float | None:
    raw = raw.strip().replace(" ", "")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw):
        raw = re.sub(r"[.,]", "", raw)
    else:
        raw = raw.replace(",", ".")
    try:
        value = float(raw)
    except ValueError:
        return None
    if suffix and suffix.lower() in ("k", "mil"):
        value *= 1000
    return value


def _annualize(value: float | None, period_hint: str | None = None) -> float | None:
    if value is None or value <= 0:
        return None
    hint = normalize(period_hint or "")
    if any(h in hint for h in ("hora", "hour")):
        return value * 1760
    if any(h in hint for h in ("mes", "month", "mensual")):
        return value * 12
    # Heurística por magnitud cuando no hay periodo explícito
    if value < 100:
        return value * 1760          # €/hora
    if value < 8000:
        return value * 12            # €/mes
    return value


def parse_salary_text(text: str | None) -> tuple[float | None, float | None]:
    """Extrae un rango salarial anual bruto de un texto libre (ES/EN)."""
    if not text:
        return None, None
    # normalize() elimina caracteres no ASCII: se convierte el símbolo € antes
    t = normalize(text.replace("€", " eur ").replace("–", "-").replace("—", "-"))
    m = RE_SALARY_RANGE.search(t)
    if m:
        lo = _to_number(m.group(1), m.group(2))
        hi = _to_number(m.group(3), m.group(4))
        period = t[m.end(): m.end() + 25]
        lo, hi = _annualize(lo, period), _annualize(hi, period)
        if lo and hi and 6000 <= lo <= 400_000 and 6000 <= hi <= 400_000:
            return min(lo, hi), max(lo, hi)
    m = RE_SALARY_SINGLE.search(t)
    if m:
        val = _annualize(_to_number(m.group(1), m.group(2)), m.group(3))
        if val and 6000 <= val <= 400_000:
            return val, val
    return None, None


def format_salary(lo: float | None, hi: float | None) -> str:
    def fmt(v: float) -> str:
        return f"{v:,.0f}".replace(",", ".")

    if lo and hi and abs(hi - lo) > 1:
        return f"{fmt(lo)} – {fmt(hi)} €/año"
    if lo or hi:
        return f"{fmt(lo or hi)} €/año"
    return "No publicado"


def _html_to_text(html: str | None) -> str:
    if not html:
        return ""
    try:
        return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    except Exception:  # noqa: BLE001
        return re.sub(r"<[^>]+>", " ", html)


def _make_id(url: str, title: str, company: str) -> str:
    return hashlib.md5(f"{url}|{title}|{company}".encode("utf-8")).hexdigest()[:12]


def _empty_df() -> pd.DataFrame:
    return pd.DataFrame(columns=COLUMNS)


# ---------------------------------------------------------------------------
# Fuente 1: python-jobspy
# ---------------------------------------------------------------------------
def _jobspy_site(site: str, search_term: str, location: str, results_wanted: int,
                 hours_old: int | None, is_remote: bool, job_type: str | None) -> pd.DataFrame:
    from jobspy import scrape_jobs  # import diferido: acelera el arranque de la app

    kwargs: dict = dict(
        site_name=[site],
        search_term=search_term,
        location=location,
        results_wanted=results_wanted,
        country_indeed="Spain",
        description_format="markdown",
        verbose=0,
    )
    if site == "indeed":
        # Indeed solo admite UNO de: hours_old | (job_type & is_remote)
        if hours_old:
            kwargs["hours_old"] = hours_old
        else:
            if is_remote:
                kwargs["is_remote"] = True
            if job_type:
                kwargs["job_type"] = job_type
    else:
        if hours_old:
            kwargs["hours_old"] = hours_old
        if is_remote:
            kwargs["is_remote"] = True
        if job_type:
            kwargs["job_type"] = job_type
    if site == "linkedin":
        kwargs["linkedin_fetch_description"] = results_wanted <= 25
    if site == "glassdoor":
        # Glassdoor no acepta operadores booleanos
        kwargs["search_term"] = re.sub(r"\s*\(.*\)\s*$", "", search_term)

    raw = scrape_jobs(**kwargs)
    if raw is None or raw.empty:
        return _empty_df()
    return _normalize_jobspy(raw, site)


def _normalize_jobspy(raw: pd.DataFrame, site: str) -> pd.DataFrame:
    rows = []
    for _, r in raw.iterrows():
        title = str(r.get("title") or "").strip()
        company = str(r.get("company") or "").strip() or "Empresa confidencial"
        url = str(r.get("job_url_direct") or r.get("job_url") or "")
        if not title or not url:
            continue
        description = str(r.get("description") or "")
        if description == "nan":
            description = ""
        location = str(r.get("location") or "").replace(", ES", ", España").strip(", ") or "España"

        interval = str(r.get("interval") or "").lower()
        factor = ANNUAL_FACTORS.get(interval, 1)
        lo = pd.to_numeric(r.get("min_amount"), errors="coerce")
        hi = pd.to_numeric(r.get("max_amount"), errors="coerce")
        lo = float(lo) * factor if pd.notna(lo) and lo > 0 else None
        hi = float(hi) * factor if pd.notna(hi) and hi > 0 else None
        if not lo and not hi:
            lo, hi = parse_salary_text(description)

        is_remote = bool(r.get("is_remote")) if pd.notna(r.get("is_remote")) else False
        job_type = r.get("job_type")
        job_type = str(job_type) if job_type is not None and str(job_type) != "nan" else ""

        rows.append({
            "ID": _make_id(url, title, company),
            "Título": title,
            "Empresa": company,
            "Ubicación": location,
            "Salario_Min": lo,
            "Salario_Max": hi,
            "Modalidad": "Teletrabajo (Remoto)" if is_remote else "",
            "Portal": SITE_LABELS.get(site, site.title()),
            "Fecha": pd.to_datetime(r.get("date_posted"), errors="coerce"),
            "Enlace": url,
            "Descripción": description,
            "_job_type": job_type,
        })
    return pd.DataFrame(rows) if rows else _empty_df()


# ---------------------------------------------------------------------------
# Fuente 2: APIs públicas abiertas
# ---------------------------------------------------------------------------
def _keyword_tokens(keyword: str, area: str) -> list[str]:
    tokens = [normalize(t) for t in re.split(r"[\s,/]+", keyword or "") if len(t) > 2]
    if not tokens and area in JOB_AREAS:
        tokens = [m.strip() for m in JOB_AREAS[area]["match"]]
    return tokens


def _matches_keyword(text_norm: str, tokens: list[str]) -> bool:
    return not tokens or any(t in text_norm for t in tokens)


def _fetch_remotive(keyword: str, area: str, max_results: int) -> pd.DataFrame:
    params = {"limit": 150}
    if keyword.strip():
        params["search"] = keyword.strip()
    resp = requests.get("https://remotive.com/api/remote-jobs", params=params, headers=HEADERS, timeout=HTTP_TIMEOUT)
    resp.raise_for_status()
    jobs = resp.json().get("jobs", [])
    # La API ya filtra por palabra clave; aquí solo se acota por área profesional
    tokens = _keyword_tokens("", area)
    rows = []
    for j in jobs:
        region = j.get("candidate_required_location") or ""
        if region and not _REMOTE_OK_HINTS.search(region):
            continue  # excluir ofertas limitadas a EE.UU., LATAM, etc.
        title = j.get("title") or ""
        desc = _html_to_text(j.get("description"))
        if not _matches_keyword(normalize(f"{title} {j.get('category', '')}"), tokens):
            continue
        lo, hi = parse_salary_text(j.get("salary") or "")
        if not lo:
            lo, hi = parse_salary_text(desc)
        url = j.get("url") or ""
        company = j.get("company_name") or "Empresa confidencial"
        rows.append({
            "ID": _make_id(url, title, company),
            "Título": title,
            "Empresa": company,
            "Ubicación": f"Remoto ({region or 'Worldwide'})",
            "Salario_Min": lo,
            "Salario_Max": hi,
            "Modalidad": "Teletrabajo (Remoto)",
            "Portal": SITE_LABELS["remotive"],
            "Fecha": pd.to_datetime(j.get("publication_date"), errors="coerce"),
            "Enlace": url,
            "Descripción": desc,
            "_job_type": j.get("job_type") or "",
        })
        if len(rows) >= max_results:
            break
    return pd.DataFrame(rows) if rows else _empty_df()


def _fetch_arbeitnow(keyword: str, area: str, max_results: int, pages: int = 3) -> pd.DataFrame:
    tokens = _keyword_tokens(keyword, area)
    rows = []
    for page in range(1, pages + 1):
        resp = requests.get("https://www.arbeitnow.com/api/job-board-api", params={"page": page},
                            headers=HEADERS, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
        data = resp.json().get("data", [])
        if not data:
            break
        for j in data:
            location = j.get("location") or ""
            remote = bool(j.get("remote"))
            if not (_SPAIN_HINTS.search(normalize(location)) or remote):
                continue
            title = j.get("title") or ""
            desc = _html_to_text(j.get("description"))
            if not _matches_keyword(normalize(f"{title} {' '.join(j.get('tags') or [])}"), tokens):
                continue
            lo, hi = parse_salary_text(desc)
            url = j.get("url") or ""
            company = j.get("company_name") or "Empresa confidencial"
            created = j.get("created_at")
            fecha = pd.to_datetime(created, unit="s", errors="coerce") if isinstance(created, (int, float)) else pd.to_datetime(created, errors="coerce")
            rows.append({
                "ID": _make_id(url, title, company),
                "Título": title,
                "Empresa": company,
                "Ubicación": f"{location} (Remoto)" if remote else location,
                "Salario_Min": lo,
                "Salario_Max": hi,
                "Modalidad": "Teletrabajo (Remoto)" if remote else "",
                "Portal": SITE_LABELS["arbeitnow"],
                "Fecha": fecha,
                "Enlace": url,
                "Descripción": desc,
                "_job_type": ", ".join(j.get("job_types") or []),
            })
            if len(rows) >= max_results:
                break
        if len(rows) >= max_results:
            break
    return pd.DataFrame(rows) if rows else _empty_df()


# ---------------------------------------------------------------------------
# Orquestador (cacheado 30 min)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=1800, show_spinner=False)
def run_live_search(
    keyword: str,
    area: str,
    location: str,
    visado: str,
    titulo: str,
    hours_old: int | None,
    is_remote: bool,
    job_type: str | None,
    results_wanted: int,
    sites: tuple[str, ...],
    include_open_apis: bool,
) -> tuple[pd.DataFrame, list[str]]:
    """
    Ejecuta la búsqueda en todas las fuentes en paralelo.
    Devuelve (DataFrame normalizado y clasificado, lista de avisos/errores por fuente).
    """
    base_term = build_search_term(keyword, area, boolean=False)
    boolean_term = build_search_term(keyword, area, visado, titulo, boolean=True)
    loc = location if location and location != "España" else "Spain"
    if loc != "Spain" and "spain" not in loc.lower() and "españa" not in loc.lower():
        loc = f"{loc}, Spain"

    tasks: dict[str, tuple] = {}
    for site in sites:
        tasks[f"{site}|base"] = (_jobspy_site, site, base_term, loc, results_wanted, hours_old, is_remote, job_type)
        # Complemento booleano: misma búsqueda + términos de visado/relocation/titulación
        if boolean_term != base_term and site in ("indeed", "linkedin"):
            tasks[f"{site}|boolean"] = (_jobspy_site, site, boolean_term, loc, max(10, results_wanted // 2),
                                        hours_old, is_remote, job_type)
    if include_open_apis:
        api_kw = (keyword or "").strip()
        tasks["remotive|api"] = (_fetch_remotive, api_kw, area, results_wanted)
        tasks["arbeitnow|api"] = (_fetch_arbeitnow, api_kw, area, results_wanted)

    frames: list[pd.DataFrame] = []
    messages: list[str] = []
    with ThreadPoolExecutor(max_workers=max(1, len(tasks))) as pool:
        futures = {name: pool.submit(fn, *args) for name, (fn, *args) in tasks.items()}
        for name, fut in futures.items():
            site = name.split("|")[0]
            label = SITE_LABELS.get(site, site)
            try:
                df = fut.result(timeout=SOURCE_TIMEOUT)
                if df is not None and not df.empty:
                    frames.append(df)
                elif name.endswith("|base") or name.endswith("|api"):
                    messages.append(f"ℹ️ {label}: sin resultados para esta búsqueda.")
            except FuturesTimeout:
                messages.append(f"⏱️ {label}: tiempo de espera agotado ({SOURCE_TIMEOUT}s).")
            except Exception as exc:  # noqa: BLE001
                logger.warning("Fuente %s falló: %s", name, exc)
                short = str(exc).splitlines()[0][:160] if str(exc) else exc.__class__.__name__
                messages.append(f"⚠️ {label}: no disponible temporalmente ({short}).")

    if not frames:
        return _empty_df(), messages

    df = pd.concat(frames, ignore_index=True)
    df = df.drop_duplicates(subset=["ID"])
    # Deduplicar la misma oferta publicada en varios portales
    df["_dedup"] = df["Título"].map(normalize) + "|" + df["Empresa"].map(normalize)
    df = df.drop_duplicates(subset=["_dedup"]).drop(columns=["_dedup"])

    df["Salario_Min"] = pd.to_numeric(df["Salario_Min"], errors="coerce")
    df["Salario_Max"] = pd.to_numeric(df["Salario_Max"], errors="coerce")
    df["Salario_Anual"] = df[["Salario_Min", "Salario_Max"]].mean(axis=1, skipna=True)
    df["Salario"] = [format_salary(lo if pd.notna(lo) else None, hi if pd.notna(hi) else None)
                     for lo, hi in zip(df["Salario_Min"], df["Salario_Max"])]
    df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce", utc=True).dt.tz_localize(None)
    df["Descripción"] = df["Descripción"].fillna("").astype(str)
    df["Modalidad"] = df["Modalidad"].fillna("")

    df = tag_dataframe(df)

    # Filtro de antigüedad también para fuentes que no lo admiten de forma nativa
    if hours_old:
        limit = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours_old + 24)
        df = df[df["Fecha"].isna() | (df["Fecha"] >= limit)]

    df = df.sort_values("Fecha", ascending=False, na_position="last").reset_index(drop=True)
    return df, messages
