"""
Áreas profesionales, palabras clave sugeridas y mapeos de filtros de la aplicación.
"""

from __future__ import annotations

TODAS_AREAS = "Todas las áreas"

# Área -> configuración
# - keywords: términos sugeridos (se muestran como ayuda y se usan si no hay palabra clave)
# - match: raíces (sin tildes, minúsculas) para clasificar una oferta dentro del área
# - search_term: término por defecto para la búsqueda en vivo cuando el usuario no escribe nada
JOB_AREAS: dict[str, dict] = {
    "Ingeniería y Construcción": {
        "keywords": ["Ingeniero Civil", "Ingeniero de Caminos", "Jefe de Obra", "Técnico de Obra", "Ingeniero de Estructuras", "Topógrafo", "Encargado de Obra"],
        "match": ["ingenier", "obra", "construcc", "civil", "estructur", "topograf", "caminos", "infraestructur", "engineer", "construction", "site manager"],
        "search_term": "ingeniero",
    },
    "Arquitectura y BIM": {
        "keywords": ["Arquitecto", "BIM Manager", "BIM Modeler", "Delineante", "Revit", "Coordinador BIM", "Arquitecto Técnico"],
        "match": ["arquitect", "bim", "revit", "delineante", "autocad", "architect", "aparejador", "interiorismo"],
        "search_term": "BIM",
    },
    "Tecnología e Informática (IT)": {
        "keywords": ["Desarrollador", "Python", "Java", "Frontend", "DevOps", "Data Analyst", "Data Engineer", "QA Tester", "Ciberseguridad", "Soporte IT"],
        "match": ["desarroll", "developer", "programad", "software", "python", "java", "frontend", "backend", "full stack", "fullstack", "devops", "data ", "datos", "cloud", "sistemas", "it ", "ciberseg", "security", "qa ", "tester", "react", "sql", "machine learning", "ia "],
        "search_term": "desarrollador",
    },
    "Administración y Finanzas": {
        "keywords": ["Administrativo", "Contable", "Controller Financiero", "Auxiliar Administrativo", "Analista Financiero", "Tesorería", "Auditor"],
        "match": ["administrativ", "contab", "financ", "finance", "accounting", "controller", "auditor", "tesorer", "facturac", "fiscal", "nominas"],
        "search_term": "administrativo",
    },
    "Educación y Formación": {
        "keywords": ["Profesor", "Maestro", "Formador", "Profesor de Inglés", "Educador Infantil", "Tutor", "Orientador"],
        "match": ["profesor", "maestr", "docente", "formador", "educador", "teacher", "tutor", "ensenanza", "academia", "colegio", "orientador"],
        "search_term": "profesor",
    },
    "Sanidad y Salud": {
        "keywords": ["Enfermero", "Médico", "Fisioterapeuta", "Auxiliar de Enfermería", "Farmacéutico", "Odontólogo", "Psicólogo", "Gerocultor"],
        "match": ["enfermer", "medic", "fisioterap", "farmac", "sanitari", "salud", "hospital", "odontolog", "psicolog", "nurse", "doctor", "clinic", "gerocultor", "tcae"],
        "search_term": "enfermero",
    },
    "Hostelería y Turismo": {
        "keywords": ["Camarero", "Cocinero", "Recepcionista de Hotel", "Jefe de Cocina", "Ayudante de Cocina", "Gobernanta", "Guía Turístico"],
        "match": ["camarer", "cociner", "cocina", "hotel", "recepcion", "hosteler", "turism", "restaurante", "chef", "barista", "gobernant", "hospitality"],
        "search_term": "camarero",
    },
    "Comercio y Ventas": {
        "keywords": ["Comercial", "Dependiente", "Key Account Manager", "Asesor Comercial", "Jefe de Tienda", "Cajero", "Sales Representative"],
        "match": ["comercial", "venta", "vendedor", "dependient", "tienda", "retail", "sales", "account manager", "cajer", "key account", "business development"],
        "search_term": "comercial",
    },
    "Logística y Transporte": {
        "keywords": ["Mozo de Almacén", "Conductor", "Carretillero", "Jefe de Logística", "Repartidor", "Supply Chain", "Planificador"],
        "match": ["logistic", "almacen", "transport", "conductor", "carretiller", "repartidor", "supply chain", "chofer", "mozo", "warehouse", "driver", "flota"],
        "search_term": "logística",
    },
    "Industria y Producción": {
        "keywords": ["Operario de Producción", "Técnico de Mantenimiento", "Ingeniero de Procesos", "Jefe de Planta", "Soldador", "Electromecánico", "Calidad"],
        "match": ["operari", "produccion", "mantenimiento", "planta", "industrial", "soldador", "electromecan", "fabrica", "calidad", "manufactur", "proceso", "electricista", "mecanico"],
        "search_term": "operario producción",
    },
    "Marketing y Comunicación": {
        "keywords": ["Marketing Digital", "Community Manager", "SEO", "Content Manager", "Diseñador Gráfico", "Periodista", "Growth Marketing"],
        "match": ["marketing", "comunicac", "community manager", "seo", "sem", "content", "contenido", "redes sociales", "social media", "disenador", "designer", "periodist", "brand", "publicidad"],
        "search_term": "marketing",
    },
    "Recursos Humanos": {
        "keywords": ["Técnico de RRHH", "Recruiter", "HR Business Partner", "Técnico de Selección", "Nóminas", "Talent Acquisition"],
        "match": ["recursos humanos", "rrhh", "rr.hh", "human resources", "recruit", "seleccion", "talent", "hr ", "nominas", "people"],
        "search_term": "recursos humanos",
    },
    "Legal": {
        "keywords": ["Abogado", "Asesor Jurídico", "Paralegal", "Compliance", "Procurador", "Legal Counsel"],
        "match": ["abogad", "juridic", "legal", "paralegal", "compliance", "procurador", "lawyer", "counsel", "notari", "letrad"],
        "search_term": "abogado",
    },
    "Empleo Público": {
        "keywords": ["Oposiciones", "Auxiliar Administrativo Estado", "Bolsa de Empleo", "Ayuntamiento", "Técnico de Administración Pública"],
        "match": ["oposicion", "ayuntamiento", "publico", "publica", "administracion general", "funcionari", "bolsa de empleo", "convocatoria", "diputacion", "consejeria", "ministerio"],
        "search_term": "empleo público",
    },
}


def get_areas() -> list[str]:
    return [TODAS_AREAS] + list(JOB_AREAS.keys())


def get_area_keywords(area: str) -> list[str]:
    return JOB_AREAS.get(area, {}).get("keywords", [])


def get_area_default_term(area: str) -> str:
    return JOB_AREAS.get(area, {}).get("search_term", "")


# ---------------------------------------------------------------------------
# Opciones de filtros
# ---------------------------------------------------------------------------
SALARY_OPTIONS: dict[str, int] = {
    "Sin especificar": 0,
    "Desde 18.000 €/año": 18_000,
    "Desde 24.000 €/año": 24_000,
    "Desde 30.000 €/año": 30_000,
    "Desde 36.000 €/año": 36_000,
    "Desde 45.000 €/año": 45_000,
    "Desde 60.000 €/año": 60_000,
}

MODALIDAD_OPTIONS = ["Todos", "Presencial", "Híbrido", "Teletrabajo (Remoto)"]

CONTRATO_OPTIONS = ["Todos", "Indefinido", "Temporal", "Autónomo / Freelance", "Prácticas / Beca"]

JORNADA_OPTIONS = ["Todas", "Jornada Completa", "Media Jornada", "Intensiva"]

EXPERIENCIA_OPTIONS = ["Cualquiera", "Sin experiencia", "1-2 años", "3-5 años", "+5 años"]

# Opción -> horas de antigüedad máxima (None = sin límite)
FECHA_OPTIONS: dict[str, int | None] = {
    "Cualquier fecha": None,
    "Últimas 24 horas": 24,
    "Últimos 3 días": 72,
    "Última semana": 168,
    "Último mes": 720,
}

VISADO_TODOS = "Todos (sin filtro de visado)"
VISADO_SPONSOR = "Con patrocinio de visado / Visa Sponsorship (Ley de Emprendedores / PAC)"
VISADO_NOMADA = "Compatible con Visado Nómada Digital (Teletrabajo Internacional)"
VISADO_RELOCATION = "No requiere permiso previo / Empresas internacionales (Relocation)"
VISADO_OPTIONS = [VISADO_TODOS, VISADO_SPONSOR, VISADO_NOMADA, VISADO_RELOCATION]

TITULO_CUALQUIERA = "Cualquier requisito"
TITULO_SIN = "Sin requisito de título homologado (Valora experiencia / Portfolio / Certificaciones)"
TITULO_TRAMITE = "Título en trámite de homologación / Equivalencia aceptada"
TITULO_REQUIERE = "Requiere título homologado / Colegiación oficial en España"
TITULO_OPTIONS = [TITULO_CUALQUIERA, TITULO_SIN, TITULO_TRAMITE, TITULO_REQUIERE]

IDIOMA_OPTIONS = ["Español", "Inglés", "Portugués", "Catalán/Valenciano", "Otros"]

# Términos booleanos que se añaden a la búsqueda en vivo según el filtro de visado
VISADO_QUERY_TERMS: dict[str, list[str]] = {
    VISADO_SPONSOR: ["visa sponsorship", "patrocinio de visado", "permiso de trabajo", "ley de emprendedores"],
    VISADO_NOMADA: ["remote", "teletrabajo", "nómada digital", "full remote"],
    VISADO_RELOCATION: ["relocation", "reubicación", "relocation package", "international"],
}

TITULO_QUERY_TERMS: dict[str, list[str]] = {
    TITULO_SIN: ["sin titulación", "experiencia demostrable", "portfolio"],
    TITULO_TRAMITE: ["homologación en trámite", "equivalencia"],
    TITULO_REQUIERE: ["título homologado", "colegiado"],
}
