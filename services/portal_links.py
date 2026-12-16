"""
Capa 2 — Buscador inteligente multi-portal.

Genera URLs de búsqueda ya filtradas (cargo, ubicación, modalidad, fecha, contrato y
términos de visado/relocation) para los 13 principales portales de empleo de España y Europa.

Nota: cada portal admite un subconjunto distinto de filtros por URL. Los filtros que
un portal no admite se inyectan, cuando tiene sentido, como palabras clave adicionales.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import quote, quote_plus, urlencode

from data.job_categories import (
    TITULO_CUALQUIERA,
    VISADO_NOMADA,
    VISADO_RELOCATION,
    VISADO_SPONSOR,
    VISADO_TODOS,
)

CAT_GENERALISTAS = "Generalistas"
CAT_ESPECIALIZADOS = "Especializados / ETT"
CAT_MOVILIDAD = "Movilidad Internacional y Empleo Público"
CATEGORIES = [CAT_GENERALISTAS, CAT_ESPECIALIZADOS, CAT_MOVILIDAD]


@dataclass
class SearchContext:
    keyword: str = ""
    location: str = "España"          # texto más específico (ciudad > provincia > comunidad)
    provincia: str = ""               # "" si no hay provincia seleccionada
    nuts: str | None = None           # código NUTS-2 de la comunidad (EURES)
    modalidad: str = "Todos"
    contrato: str = "Todos"
    jornada: str = "Todas"
    hours_old: int | None = None
    visado: str = VISADO_TODOS
    titulo: str = TITULO_CUALQUIERA
    idiomas: list[str] = field(default_factory=list)

    @property
    def is_spain_wide(self) -> bool:
        return self.location in ("", "España")

    @property
    def mobility_terms(self) -> str:
        """Términos cortos de movilidad para portales sin operadores booleanos."""
        if self.visado == VISADO_SPONSOR:
            return "visa sponsorship"
        if self.visado == VISADO_RELOCATION:
            return "relocation"
        if self.visado == VISADO_NOMADA:
            return "remoto"
        return ""

    @property
    def boolean_mobility(self) -> str:
        """Bloque booleano para portales que lo admiten (Indeed, LinkedIn, Jooble)."""
        if self.visado == VISADO_SPONSOR:
            return '("visa sponsorship" OR "patrocinio de visado" OR "permiso de trabajo")'
        if self.visado == VISADO_RELOCATION:
            return '("relocation" OR "reubicación" OR "relocation package")'
        if self.visado == VISADO_NOMADA:
            return '("remote" OR "teletrabajo" OR "full remote")'
        return ""

    def kw(self, boolean: bool = False, include_portugues: bool = True) -> str:
        parts = [self.keyword.strip()]
        mob = self.boolean_mobility if boolean else self.mobility_terms
        if mob:
            parts.append(mob)
        if include_portugues and "Portugués" in self.idiomas:
            parts.append("portugués")
        return " ".join(p for p in parts if p).strip()


@dataclass
class Portal:
    key: str
    name: str
    domain: str
    category: str
    specialty: str
    icon: str
    url: str = ""
    applied_filters: list[str] = field(default_factory=list)


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


# ---------------------------------------------------------------------------
# Constructores por portal
# ---------------------------------------------------------------------------
def _infojobs(ctx: SearchContext) -> tuple[str, list[str]]:
    applied = []
    keyword = ctx.kw()
    # InfoJobs filtra provincias mediante IDs internos; se inyecta la ubicación en la palabra clave
    if not ctx.is_spain_wide:
        keyword = f"{keyword} {ctx.location}".strip()
        applied.append("ubicación")
    params = {"keyword": keyword}
    since = {24: "_24_HOURS", 72: "_7_DAYS", 168: "_7_DAYS", 720: "_15_DAYS"}
    if ctx.hours_old in since:
        params["sinceDate"] = since[ctx.hours_old]
        applied.append("fecha")
    if ctx.modalidad == "Teletrabajo (Remoto)":
        params["keyword"] = f"{params['keyword']} teletrabajo".strip()
        applied.append("teletrabajo")
    elif ctx.modalidad == "Híbrido":
        params["keyword"] = f"{params['keyword']} híbrido".strip()
        applied.append("híbrido")
    if ctx.keyword:
        applied.insert(0, "cargo")
    return "https://www.infojobs.net/jobsearch/search-results/list.xhtml?" + urlencode(params), applied


def _indeed(ctx: SearchContext) -> tuple[str, list[str]]:
    applied = ["cargo"] if ctx.keyword else []
    params = {"q": ctx.kw(boolean=True), "l": "" if ctx.is_spain_wide else ctx.location}
    if not ctx.is_spain_wide:
        applied.append("ubicación")
    fromage = {24: 1, 72: 3, 168: 7, 720: 14}
    if ctx.hours_old in fromage:
        params["fromage"] = fromage[ctx.hours_old]
        applied.append("fecha")
    if ctx.modalidad == "Teletrabajo (Remoto)":
        params["sc"] = "0kf:attr(DSQF7);"
        applied.append("remoto")
    elif ctx.modalidad == "Híbrido":
        params["q"] = f"{params['q']} híbrido".strip()
        applied.append("híbrido")
    jt = {"Indefinido": "permanent", "Temporal": "temporary", "Autónomo / Freelance": "contract",
          "Prácticas / Beca": "internship"}
    if ctx.contrato in jt:
        params["jt"] = jt[ctx.contrato]
        applied.append("contrato")
    elif ctx.jornada == "Media Jornada":
        params["jt"] = "parttime"
        applied.append("jornada")
    if ctx.boolean_mobility:
        applied.append("visado/relocation")
    return "https://es.indeed.com/jobs?" + urlencode(params), applied


def _linkedin(ctx: SearchContext) -> tuple[str, list[str]]:
    applied = ["cargo"] if ctx.keyword else []
    params = {"keywords": ctx.kw(boolean=True), "location": ctx.location if not ctx.is_spain_wide else "España"}
    if not ctx.is_spain_wide:
        params["location"] = f"{ctx.location}, España"
        applied.append("ubicación")
    tpr = {24: "r86400", 72: "r259200", 168: "r604800", 720: "r2592000"}
    if ctx.hours_old in tpr:
        params["f_TPR"] = tpr[ctx.hours_old]
        applied.append("fecha")
    wt = {"Presencial": "1", "Teletrabajo (Remoto)": "2", "Híbrido": "3"}
    if ctx.modalidad in wt:
        params["f_WT"] = wt[ctx.modalidad]
        applied.append("modalidad")
    jt = {"Indefinido": "F", "Temporal": "T", "Autónomo / Freelance": "C", "Prácticas / Beca": "I"}
    if ctx.contrato in jt:
        params["f_JT"] = jt[ctx.contrato]
        applied.append("contrato")
    elif ctx.jornada == "Media Jornada":
        params["f_JT"] = "P"
        applied.append("jornada")
    if ctx.boolean_mobility:
        applied.append("visado/relocation")
    return "https://www.linkedin.com/jobs/search/?" + urlencode(params), applied


def _infoempleo(ctx: SearchContext) -> tuple[str, list[str]]:
    applied = []
    path = "https://www.infoempleo.com/trabajo/"
    kw = ctx.keyword.strip()  # URL por slug: solo el cargo
    if kw:
        path += f"{slugify(kw)}/"
        applied.append("cargo")
    if not ctx.is_spain_wide:
        path += f"en_{slugify(ctx.provincia or ctx.location)}/"
        applied.append("ubicación")
    return path, applied


def _tecnoempleo(ctx: SearchContext) -> tuple[str, list[str]]:
    kw = ctx.kw()
    applied = ["cargo"] if kw else []
    if ctx.modalidad == "Teletrabajo (Remoto)":
        kw = f"{kw} teletrabajo".strip()
        applied.append("teletrabajo")
    if not ctx.is_spain_wide:
        kw = f"{kw} {ctx.provincia or ctx.location}".strip()
        applied.append("ubicación")
    return "https://www.tecnoempleo.com/ofertas-trabajo/?" + urlencode({"te": kw}), applied


def _jooble(ctx: SearchContext) -> tuple[str, list[str]]:
    applied = ["cargo"] if ctx.keyword else []
    params = {"ukw": ctx.kw()}
    if not ctx.is_spain_wide:
        params["rgns"] = ctx.location
        applied.append("ubicación")
    if ctx.mobility_terms:
        applied.append("visado/relocation")
    return "https://es.jooble.org/SearchResult?" + urlencode(params), applied


def _randstad(ctx: SearchContext) -> tuple[str, list[str]]:
    kw = ctx.keyword.strip()  # URL por slug: solo el cargo
    applied = []
    path = "https://www.randstad.es/candidatos/ofertas-empleo/"
    if kw:
        path += f"q-{slugify(kw)}/"
        applied.append("cargo")
    if not ctx.is_spain_wide:
        path += f"p-{slugify(ctx.provincia or ctx.location)}/"
        applied.append("ubicación")
    return path, applied


def _adecco(ctx: SearchContext) -> tuple[str, list[str]]:
    params = {"k": ctx.kw()}
    applied = ["cargo"] if params["k"] else []
    if not ctx.is_spain_wide:
        params["l"] = ctx.location
        applied.append("ubicación")
    return "https://www.adecco.es/ofertas-trabajo?" + urlencode(params), applied


def _turijobs(ctx: SearchContext) -> tuple[str, list[str]]:
    kw = ctx.kw()
    applied = ["cargo"] if kw else []
    path = "https://www.turijobs.com/ofertas-trabajo"
    if not ctx.is_spain_wide:
        path += f"-{slugify(ctx.provincia or ctx.location)}"
        applied.append("ubicación")
    return path + ("?" + urlencode({"keyword": kw}) if kw else ""), applied


def _trabajos_com(ctx: SearchContext) -> tuple[str, list[str]]:
    params = {"CADENA": ctx.kw()}
    applied = ["cargo"] if params["CADENA"] else []
    if not ctx.is_spain_wide:
        params["CADENA"] = f"{params['CADENA']} {ctx.location}".strip()
        applied.append("ubicación")
    return "https://www.trabajos.com/ofertas-empleo/?" + urlencode(params), applied


def _monster(ctx: SearchContext) -> tuple[str, list[str]]:
    params = {"q": ctx.kw(), "where": "" if ctx.is_spain_wide else ctx.location}
    applied = ["cargo"] if params["q"] else []
    if params["where"]:
        applied.append("ubicación")
    recency = {24: "1", 72: "3", 168: "7", 720: "30"}
    if ctx.hours_old in recency:
        params["recency"] = recency[ctx.hours_old]
        applied.append("fecha")
    return "https://www.monster.es/empleos/buscar?" + urlencode(params), applied


def _empleate(ctx: SearchContext) -> tuple[str, list[str]]:
    # Portal SPA del SEPE: los parámetros van tras el fragmento '#'
    params = {"search": ctx.kw(include_portugues=False)}
    applied = ["cargo"] if params["search"] else []
    if not ctx.is_spain_wide:
        params["location"] = ctx.provincia or ctx.location
        applied.append("ubicación")
    return "https://www.empleate.gob.es/empleo/#/trabajo?" + urlencode(params, quote_via=quote), applied


def _eures(ctx: SearchContext) -> tuple[str, list[str]]:
    applied = []
    params = [
        ("page", "1"),
        ("resultsPerPage", "50"),
        ("orderBy", "BEST_MATCH"),
        ("lang", "es"),
    ]
    kw = ctx.kw(include_portugues=False)
    if kw:
        params.append(("keywordsEverywhere", kw))
        applied.append("cargo")
    params.append(("locationCodes", (ctx.nuts or "es").lower()))
    applied.append("región NUTS" if ctx.nuts else "España")
    if ctx.idiomas:
        lang_codes = {"Español": "es", "Inglés": "en", "Portugués": "pt", "Catalán/Valenciano": "ca"}
        for idioma in ctx.idiomas:
            if idioma in lang_codes:
                params.append(("requiredLanguages", lang_codes[idioma]))
        applied.append("idiomas")
    return "https://europa.eu/eures/portal/jv-se/search?" + urlencode(params, quote_via=quote_plus), applied


PORTALS: list[tuple[Portal, callable]] = [
    (Portal("infojobs", "InfoJobs", "infojobs.net", CAT_GENERALISTAS, "Líder generalista en España. Mayor volumen de ofertas de todos los sectores.", "🟦"), _infojobs),
    (Portal("indeed", "Indeed España", "es.indeed.com", CAT_GENERALISTAS, "Metabuscador global con ofertas directas de empresas y ETT.", "🔵"), _indeed),
    (Portal("linkedin", "LinkedIn Empleos", "linkedin.com/jobs", CAT_GENERALISTAS, "Red profesional: perfiles cualificados, multinacionales y relocation.", "💼"), _linkedin),
    (Portal("infoempleo", "Infoempleo", "infoempleo.com", CAT_GENERALISTAS, "Portal generalista con fuerte presencia en empleo cualificado.", "🟧"), _infoempleo),
    (Portal("jooble", "Jooble España", "es.jooble.org", CAT_GENERALISTAS, "Agregador que unifica ofertas de cientos de webs de empleo.", "🔎"), _jooble),
    (Portal("trabajos", "Trabajos.com", "trabajos.com", CAT_GENERALISTAS, "Portal generalista veterano con ofertas en toda España.", "📄"), _trabajos_com),
    (Portal("monster", "Monster España", "monster.es", CAT_GENERALISTAS, "Portal internacional con ofertas para perfiles medios y altos.", "🟪"), _monster),
    (Portal("tecnoempleo", "Tecnoempleo", "tecnoempleo.com", CAT_ESPECIALIZADOS, "Especializado en IT, telecomunicaciones e ingeniería.", "💻"), _tecnoempleo),
    (Portal("turijobs", "Turijobs", "turijobs.com", CAT_ESPECIALIZADOS, "Especializado en turismo, hostelería y restauración.", "🏨"), _turijobs),
    (Portal("randstad", "Randstad España", "randstad.es", CAT_ESPECIALIZADOS, "ETT líder: industria, logística, oficinas y perfiles técnicos.", "🔷"), _randstad),
    (Portal("adecco", "Adecco España", "adecco.es", CAT_ESPECIALIZADOS, "ETT y consultora de RR.HH. con ofertas en toda España.", "🔴"), _adecco),
    (Portal("empleate", "Portal Empléate (SEPE)", "empleate.gob.es", CAT_MOVILIDAD, "Portal oficial del Gobierno de España (SEPE) que agrega ofertas públicas y privadas.", "🏛️"), _empleate),
    (Portal("eures", "EURES – Movilidad Profesional UE", "eures.europa.eu", CAT_MOVILIDAD, "Portal de la Comisión Europea para contratación internacional en la UE.", "🇪🇺"), _eures),
]


def build_portal_links(ctx: SearchContext) -> list[Portal]:
    """Devuelve los 13 portales con su URL parametrizada y la lista de filtros aplicados."""
    result: list[Portal] = []
    for template, builder in PORTALS:
        url, applied = builder(ctx)
        result.append(Portal(**{**template.__dict__, "url": url, "applied_filters": applied}))
    return result


def portals_by_category(ctx: SearchContext) -> dict[str, list[Portal]]:
    grouped: dict[str, list[Portal]] = {c: [] for c in CATEGORIES}
    for p in build_portal_links(ctx):
        grouped[p.category].append(p)
    return grouped
