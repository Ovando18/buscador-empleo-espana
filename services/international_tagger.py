"""
Clasificador automático de ofertas basado en reglas (ES + EN).

Analiza título + descripción (+ ubicación) de cada oferta y detecta:
  - Señales de visado / patrocinio / relocation / nómada digital
  - Requisitos de titulación: sin homologación, homologación en trámite, título homologado / colegiación
  - Idiomas solicitados
  - Modalidad (presencial / híbrido / teletrabajo), tipo de contrato, jornada y experiencia mínima

Las reglas trabajan sobre texto normalizado (minúsculas y sin tildes).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

import pandas as pd

from data.job_categories import (
    TITULO_CUALQUIERA,
    TITULO_REQUIERE,
    TITULO_SIN,
    TITULO_TRAMITE,
    VISADO_NOMADA,
    VISADO_RELOCATION,
    VISADO_SPONSOR,
    VISADO_TODOS,
)

# ---------------------------------------------------------------------------
# Badges visibles en las tarjetas
# ---------------------------------------------------------------------------
BADGE_VISADO = "🛂 Posible Visado / Relocation"
BADGE_SIN_HOMOLOGACION = "🎓 Sin Homologación Requerida"
BADGE_TRAMITE = "📄 Homologación en Trámite Aceptada"
BADGE_REQUIERE = "⚠️ Requiere Homologación / Colegiación"
BADGE_INTERNACIONAL = "🌍 Idioma Portugués / Internacional"
BADGE_NOMADA = "💻 Compatible Nómada Digital"


def normalize(text: str | None) -> str:
    """Minúsculas, sin tildes y con espacios simples."""
    if not text or not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", text.lower()).strip()


def _compile(patterns: list[str]) -> re.Pattern:
    return re.compile("|".join(f"(?:{p})" for p in patterns), re.IGNORECASE)


# ---------------------------------------------------------------------------
# Reglas (sobre texto normalizado, sin tildes)
# ---------------------------------------------------------------------------
RE_VISA = _compile([
    r"visa sponsor\w*",
    r"sponsor(?:ship|ing|ed)? (?:a |your |the )?(?:work )?visa",
    r"visa support",
    r"work permit sponsor\w*",
    r"patrocini\w* (?:de |del |el )?(?:visad\w*|visa)",
    r"tramit\w* (?:de |del |el )?(?:visad\w*|permiso de trabajo|autorizacion de (?:residencia|trabajo))",
    r"gestion(?:amos)? (?:de |del |el )?(?:visad\w*|permiso de trabajo)",
    r"ley de emprendedores",
    r"profesional altamente cualificado",
    r"highly qualified professional",
    r"\bpac\b(?= |$|\.|,)",
    r"tarjeta azul",
    r"eu blue card",
    r"blue card",
    r"autorizacion de residencia y trabajo",
    r"permiso de trabajo (?:incluido|facilitado|gestionado)",
    r"(?:we|empresa) (?:can |will )?sponsor",
])

RE_RELOCATION = _compile([
    r"relocation",
    r"relocate",
    r"reubicacion",
    r"traslado (?:a espana|incluido|pagado)",
    r"ayuda (?:al|para el|de) (?:traslado|reubicacion|mudanza)",
    r"paquete de (?:reubicacion|relocation|traslado)",
    r"international (?:candidates|applicants) (?:welcome|are welcome|accepted)",
    r"candidatos internacionales",
    r"open to (?:international|candidates from)",
    r"no (?:se )?requiere permiso (?:de trabajo )?previo",
    r"empresa (?:multinacional|internacional)",
    r"international company",
])

RE_NOMADA = _compile([
    r"nomada digital",
    r"digital nomad",
    r"teletrabajo internacional",
    r"work from anywhere",
    r"remote[- ]first",
    r"fully remote",
    r"100 ?% (?:remoto|remote|teletrabajo)",
    r"full[- ]remote",
    r"remote \(?(?:worldwide|europe|emea|eu)\)?",
    r"anywhere in (?:europe|the world|the eu)",
])

RE_REMOTE = _compile([
    r"teletrabajo", r"remoto", r"\bremote\b", r"en remoto", r"desde casa", r"work from home", r"\bwfh\b",
])

RE_HYBRID = _compile([r"hibrid\w*", r"hybrid", r"semipresencial", r"\d dias? (?:de )?teletrabajo"])

RE_SIN_HOMOLOGACION = _compile([
    r"sin (?:requisito de )?titulacion",
    r"no (?:se )?(?:requiere|necesaria|es necesaria|imprescindible) (?:la )?titulacion",
    r"no (?:se )?requiere (?:titulo|homologacion)",
    r"sin necesidad de (?:titulo|titulacion|homologacion)",
    r"titulacion no (?:necesaria|imprescindible|requerida)",
    r"no degree required",
    r"degree (?:is )?not required",
    r"or equivalent (?:practical |work )?experience",
    r"o experiencia equivalente",
    r"experiencia demostrable",
    r"se valora(?:ra)? (?:la )?experiencia (?:por encima|mas que)",
    r"portfolio",
    r"porfolio",
    r"certificacion(?:es)? (?:valorad|equivalente)",
    r"bootcamp",
    r"self[- ]taught",
    r"autodidacta",
])

RE_TRAMITE = _compile([
    r"(?:homologacion|convalidacion|equivalencia) en (?:tramite|curso|proceso)",
    r"en (?:tramite|proceso) de (?:homologacion|convalidacion|equivalencia)",
    r"titulo (?:extranjero|internacional) (?:valid|acept)\w*",
    r"se aceptan? titulos? (?:extranjeros|internacionales|equivalentes)",
    r"equivalencia (?:aceptada|de titulo|academica)",
    r"declaracion de equivalencia",
    r"foreign (?:degree|qualification)s? (?:accepted|recognised|recognized)",
    r"titulacion equivalente",
])

RE_REQUIERE = _compile([
    r"titulo homologado",
    r"titulacion homologada",
    r"homologacion (?:obligatoria|imprescindible|requerida|del titulo)",
    r"imprescindible (?:estar )?(?:homologad|colegiad)\w*",
    r"(?:estar |ser )?colegiad[oa]s?\b",
    r"colegiacion",
    r"numero de colegiad\w*",
    r"habilitacion profesional",
    r"master habilitante",
    r"titulo oficial (?:espanol|en espana)",
    r"registered nurse in spain",
    r"\bmir\b",
    r"\beir\b",
])

RE_PORTUGUES = _compile([r"portugues", r"portuguese", r"lusofon\w*", r"brasil\w*", r"brazil\w*"])
RE_INGLES = _compile([r"ingles", r"\benglish\b", r"\bc1\b", r"\bb2\b", r"bilingual", r"bilingue", r"fluent english"])
RE_CATALAN = _compile([r"catalan", r"valencian\w*", r"\bcatala\b", r"nivell c", r"nivel c de catalan"])
RE_OTROS_IDIOMAS = _compile([r"frances", r"\bfrench\b", r"aleman", r"\bgerman\b", r"italiano", r"\bitalian\b", r"neerlandes", r"\bdutch\b", r"chino", r"mandarin", r"arabe", r"\barabic\b", r"ruso", r"\brussian\b", r"polaco", r"\bswedish\b", r"sueco", r"noruego", r"danes"])
RE_ESPANOL = _compile([r"espanol", r"castellano", r"\bspanish\b"])

RE_INDEFINIDO = _compile([r"indefinid\w*", r"permanent", r"contrato fijo", r"\bfijo\b", r"estabilidad"])
RE_TEMPORAL = _compile([r"temporal", r"temporary", r"obra y servicio", r"sustitucion", r"interinidad", r"eventual", r"campana de", r"fijo discontinuo", r"\bcontract\b(?! type)"])
RE_AUTONOMO = _compile([r"autonom[oa]", r"freelance", r"free-lance", r"\bfreelancer\b", r"mercantil", r"factura", r"contractor", r"\bb2b\b"])
RE_PRACTICAS = _compile([r"practicas", r"\bbeca\b", r"becari[oa]", r"internship", r"\bintern\b", r"trainee", r"convenio (?:con la )?universi"])

RE_COMPLETA = _compile([r"jornada completa", r"tiempo completo", r"full[- ]time", r"40 ?h", r"40 horas"])
RE_MEDIA = _compile([r"media jornada", r"jornada parcial", r"tiempo parcial", r"part[- ]time", r"20 ?h(?:oras)?\b", r"\d{1,2} horas semanales"])
RE_INTENSIVA = _compile([r"jornada intensiva", r"intensiva", r"horario de manana", r"verano intensivo", r"jornada continua"])

RE_SIN_EXPERIENCIA = _compile([r"sin experiencia", r"no (?:se )?(?:requiere|necesaria|es necesaria) experiencia", r"no experience (?:required|needed)", r"primer empleo", r"recien titulad\w*", r"junior sin", r"entry[- ]level"])
RE_ANOS = re.compile(r"(?:minimo|al menos|mas de|\+)?\s*(\d{1,2})\s*(?:\+|o mas)?\s*(?:anos|years?|ano)\s*(?:de\s+|of\s+)?(?:experiencia|experience|exp\b|relevant|en puesto|en el puesto|en un puesto|trabajando)", re.IGNORECASE)
RE_ANOS_INV = re.compile(r"(?:experiencia|experience)[^.\n]{0,40}?(\d{1,2})\s*(?:\+|o mas)?\s*(?:anos|years?)", re.IGNORECASE)


@dataclass
class JobClassification:
    visa: bool = False
    relocation: bool = False
    nomada: bool = False
    sin_homologacion: bool = False
    tramite: bool = False
    requiere_homologacion: bool = False
    idiomas: list[str] = field(default_factory=list)
    modalidad: str = "Presencial"
    contrato: str = "No especificado"
    jornada: str = "No especificada"
    experiencia_min: int | None = None
    badges: list[str] = field(default_factory=list)


def detect_modalidad(text_norm: str, is_remote: bool | None = None) -> str:
    if RE_HYBRID.search(text_norm):
        return "Híbrido"
    if is_remote or RE_REMOTE.search(text_norm) or RE_NOMADA.search(text_norm):
        return "Teletrabajo (Remoto)"
    return "Presencial"


def detect_contrato(text_norm: str, job_type: str | None = None) -> str:
    jt = normalize(job_type or "")
    if RE_PRACTICAS.search(text_norm) or "intern" in jt:
        return "Prácticas / Beca"
    if RE_AUTONOMO.search(text_norm):
        return "Autónomo / Freelance"
    if RE_INDEFINIDO.search(text_norm):
        return "Indefinido"
    if RE_TEMPORAL.search(text_norm) or "temporary" in jt or "contract" in jt:
        return "Temporal"
    return "No especificado"


def detect_jornada(text_norm: str, job_type: str | None = None) -> str:
    jt = normalize(job_type or "")
    if RE_INTENSIVA.search(text_norm):
        return "Intensiva"
    if RE_MEDIA.search(text_norm) or "parttime" in jt or "part" in jt:
        return "Media Jornada"
    if RE_COMPLETA.search(text_norm) or "fulltime" in jt or "full" in jt:
        return "Jornada Completa"
    return "No especificada"


def detect_experiencia(text_norm: str) -> int | None:
    if RE_SIN_EXPERIENCIA.search(text_norm):
        return 0
    years = [int(m) for m in RE_ANOS.findall(text_norm) if 0 < int(m) <= 30]
    years += [int(m) for m in RE_ANOS_INV.findall(text_norm) if 0 < int(m) <= 30]
    return min(years) if years else None


def detect_idiomas(text_norm: str) -> list[str]:
    idiomas: list[str] = []
    if RE_ESPANOL.search(text_norm):
        idiomas.append("Español")
    if RE_INGLES.search(text_norm):
        idiomas.append("Inglés")
    if RE_PORTUGUES.search(text_norm):
        idiomas.append("Portugués")
    if RE_CATALAN.search(text_norm):
        idiomas.append("Catalán/Valenciano")
    if RE_OTROS_IDIOMAS.search(text_norm):
        idiomas.append("Otros")
    return idiomas


def _looks_spanish(text_norm: str) -> bool:
    hits = sum(text_norm.count(w) for w in (" de la ", " para ", " con ", " experiencia", " empresa", " trabajo", " buscamos", " ofrecemos"))
    return hits >= 2


def classify_job(
    title: str | None,
    description: str | None,
    location: str | None = "",
    is_remote: bool | None = None,
    job_type: str | None = None,
) -> JobClassification:
    """Clasifica una oferta a partir de su texto."""
    text = normalize(f"{title or ''} . {description or ''} . {location or ''}")
    c = JobClassification()

    c.visa = bool(RE_VISA.search(text))
    c.relocation = bool(RE_RELOCATION.search(text))
    c.nomada = bool(RE_NOMADA.search(text))
    c.requiere_homologacion = bool(RE_REQUIERE.search(text))
    c.tramite = bool(RE_TRAMITE.search(text))
    # 'Sin homologación' solo si no hay un requisito explícito de homologación
    c.sin_homologacion = bool(RE_SIN_HOMOLOGACION.search(text)) and not c.requiere_homologacion

    c.idiomas = detect_idiomas(text)
    if "Español" not in c.idiomas and _looks_spanish(text):
        c.idiomas.insert(0, "Español")

    c.modalidad = detect_modalidad(text, is_remote)
    if c.modalidad == "Teletrabajo (Remoto)" and RE_NOMADA.search(text):
        c.nomada = True
    c.contrato = detect_contrato(text, job_type)
    c.jornada = detect_jornada(text, job_type)
    c.experiencia_min = detect_experiencia(text)

    # Badges
    if c.visa or c.relocation:
        c.badges.append(BADGE_VISADO)
    if c.nomada:
        c.badges.append(BADGE_NOMADA)
    if c.requiere_homologacion:
        c.badges.append(BADGE_REQUIERE)
    elif c.tramite:
        c.badges.append(BADGE_TRAMITE)
    elif c.sin_homologacion:
        c.badges.append(BADGE_SIN_HOMOLOGACION)
    if "Portugués" in c.idiomas or (c.idiomas and c.idiomas != ["Español"] and ("Inglés" in c.idiomas or "Otros" in c.idiomas) and (c.visa or c.relocation or c.nomada)):
        c.badges.append(BADGE_INTERNACIONAL)
    return c


def tag_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Añade columnas de clasificación a un DataFrame normalizado de ofertas."""
    if df.empty:
        for col in ["Etiquetas_Internacionales", "Idiomas", "Contrato", "Jornada", "Experiencia_Min",
                    "_visa", "_relocation", "_nomada", "_sin_homol", "_tramite", "_requiere"]:
            df[col] = pd.Series(dtype="object")
        return df

    rows = []
    for _, r in df.iterrows():
        c = classify_job(
            r.get("Título"),
            r.get("Descripción"),
            r.get("Ubicación"),
            r.get("Modalidad") == "Teletrabajo (Remoto)",
            r.get("_job_type"),
        )
        modalidad = r.get("Modalidad") if r.get("Modalidad") in ("Teletrabajo (Remoto)", "Híbrido") else c.modalidad
        if modalidad == "Teletrabajo (Remoto)" and c.modalidad == "Híbrido":
            modalidad = "Híbrido"
        rows.append({
            "Etiquetas_Internacionales": " | ".join(c.badges),
            "Idiomas": ", ".join(c.idiomas),
            "Modalidad": modalidad,
            "Contrato": c.contrato,
            "Jornada": c.jornada,
            "Experiencia_Min": c.experiencia_min,
            "_visa": c.visa,
            "_relocation": c.relocation,
            "_nomada": c.nomada or modalidad == "Teletrabajo (Remoto)" and c.relocation,
            "_sin_homol": c.sin_homologacion,
            "_tramite": c.tramite,
            "_requiere": c.requiere_homologacion,
        })
    tags = pd.DataFrame(rows, index=df.index)
    out = df.drop(columns=[c for c in tags.columns if c in df.columns])
    return pd.concat([out, tags], axis=1)


# ---------------------------------------------------------------------------
# Filtros por clasificación (usados por la app)
# ---------------------------------------------------------------------------
def mask_visado(df: pd.DataFrame, opcion: str) -> pd.Series:
    if df.empty or opcion == VISADO_TODOS:
        return pd.Series(True, index=df.index)
    if opcion == VISADO_SPONSOR:
        return df["_visa"].astype(bool)
    if opcion == VISADO_NOMADA:
        return df["_nomada"].astype(bool) | (df["Modalidad"] == "Teletrabajo (Remoto)")
    if opcion == VISADO_RELOCATION:
        return df["_relocation"].astype(bool) | df["_visa"].astype(bool)
    return pd.Series(True, index=df.index)


def mask_titulo(df: pd.DataFrame, opcion: str) -> pd.Series:
    if df.empty or opcion == TITULO_CUALQUIERA:
        return pd.Series(True, index=df.index)
    if opcion == TITULO_SIN:
        # Explícitamente sin requisito, o al menos sin exigir homologación
        return ~df["_requiere"].astype(bool)
    if opcion == TITULO_TRAMITE:
        return df["_tramite"].astype(bool) | df["_sin_homol"].astype(bool)
    if opcion == TITULO_REQUIERE:
        return df["_requiere"].astype(bool)
    return pd.Series(True, index=df.index)


def mask_idiomas(df: pd.DataFrame, idiomas: list[str]) -> pd.Series:
    if df.empty or not idiomas:
        return pd.Series(True, index=df.index)
    col = df["Idiomas"].fillna("")
    mask = pd.Series(False, index=df.index)
    for idioma in idiomas:
        mask |= col.str.contains(idioma, regex=False)
        if idioma == "Español":
            mask |= col.eq("")  # Ofertas sin idioma explícito se asumen en español
    return mask


def mask_experiencia(df: pd.DataFrame, opcion: str) -> pd.Series:
    if df.empty or opcion == "Cualquiera":
        return pd.Series(True, index=df.index)
    exp = pd.to_numeric(df["Experiencia_Min"], errors="coerce")
    unknown = exp.isna()
    if opcion == "Sin experiencia":
        return unknown | (exp == 0)
    if opcion == "1-2 años":
        return unknown | ((exp >= 1) & (exp <= 2))
    if opcion == "3-5 años":
        return unknown | ((exp >= 3) & (exp <= 5))
    if opcion == "+5 años":
        return unknown | (exp >= 5)
    return pd.Series(True, index=df.index)
