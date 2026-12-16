"""
Buscador de Empleo España — Panel de búsqueda unificada de ofertas de empleo.

Ejecutar en local:
    streamlit run app.py
"""

from __future__ import annotations

import html
import io
import re
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Empleo España | Panel de Búsqueda", page_icon="🇪🇸", layout="wide")

from data.job_categories import (  # noqa: E402
    CONTRATO_OPTIONS,
    EXPERIENCIA_OPTIONS,
    FECHA_OPTIONS,
    IDIOMA_OPTIONS,
    JOB_AREAS,
    JORNADA_OPTIONS,
    MODALIDAD_OPTIONS,
    SALARY_OPTIONS,
    TITULO_OPTIONS,
    TODAS_AREAS,
    VISADO_OPTIONS,
    VISADO_TODOS,
    get_area_keywords,
    get_areas,
)
from data.spain_locations import (  # noqa: E402
    TODA_ESPANA,
    TODAS,
    get_ciudades,
    get_comunidad_de_provincia,
    get_comunidades,
    get_location_terms,
    get_nuts_code,
    get_provincias,
    get_search_location,
)
from services.international_tagger import (  # noqa: E402
    BADGE_INTERNACIONAL,
    BADGE_NOMADA,
    BADGE_REQUIERE,
    BADGE_SIN_HOMOLOGACION,
    BADGE_TRAMITE,
    BADGE_VISADO,
    mask_experiencia,
    mask_idiomas,
    mask_titulo,
    mask_visado,
    normalize,
)
from services.portal_links import CATEGORIES, SearchContext, portals_by_category  # noqa: E402
from services.scraper import SITE_LABELS, build_search_term, run_live_search  # noqa: E402

# ---------------------------------------------------------------------------
# Paleta
# ---------------------------------------------------------------------------
ROJO = "#AA151B"
ORO = "#F1BF00"
FONDO = "#F8F9FA"
CARD = "#FFFFFF"
BORDE = "#E2E8F0"
TEXTO = "#1E293B"
TEXTO_2 = "#64748B"
PALETTE_SEQ = [ROJO, ORO, "#7A0F14", "#C9A100", "#D9545A", "#F7D866", "#4A0A0D", "#8C6F00"]

PAGE_SIZE = 15

# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
st.markdown(
    f"""
<style>
    .stApp {{ background-color: {FONDO}; }}
    html, body, [class*="css"] {{ color: {TEXTO}; font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif; }}
    .block-container {{ padding-top: 3.2rem; padding-bottom: 3rem; max-width: 1400px; }}

    /* Cabecera */
    .es-flag-strip {{ height: 6px; width: 100%; border-radius: 3px;
        background: linear-gradient(to right, {ROJO} 0%, {ROJO} 25%, {ORO} 25%, {ORO} 75%, {ROJO} 75%, {ROJO} 100%); }}
    .es-header {{ background: {CARD}; border: 1px solid {BORDE}; border-radius: 12px; padding: 0 0 1.1rem 0;
        box-shadow: 0 1px 3px rgba(15,23,42,.06); margin-bottom: 1.2rem; overflow: hidden; }}
    .es-header-body {{ padding: 1.1rem 1.6rem 0 1.6rem; display: flex; align-items: center; gap: 1rem; }}
    .es-header h1 {{ font-size: 1.85rem; font-weight: 750; color: {TEXTO}; margin: 0; letter-spacing: -0.02em; padding: 0; }}
    .es-header h1 span {{ color: {ROJO}; }}
    .es-header p {{ color: {TEXTO_2}; margin: .25rem 0 0 0; font-size: .95rem; }}
    .es-emblem {{ font-size: 2.3rem; line-height: 1; }}

    /* KPIs */
    .kpi {{ background: {CARD}; border: 1px solid {BORDE}; border-radius: 12px; padding: 1rem 1.2rem;
        box-shadow: 0 1px 3px rgba(15,23,42,.05); border-top: 3px solid {ROJO}; height: 100%; }}
    .kpi.gold {{ border-top-color: {ORO}; }}
    .kpi-label {{ color: {TEXTO_2}; font-size: .78rem; text-transform: uppercase; letter-spacing: .05em; font-weight: 600; }}
    .kpi-value {{ color: {TEXTO}; font-size: 1.7rem; font-weight: 750; margin-top: .2rem; }}
    .kpi-sub {{ color: {TEXTO_2}; font-size: .78rem; }}

    /* Tarjetas de oferta */
    .job-card {{ background: {CARD}; border: 1px solid {BORDE}; border-radius: 12px; padding: 1.05rem 1.3rem .7rem 1.3rem;
        box-shadow: 0 1px 3px rgba(15,23,42,.05); border-left: 4px solid {ROJO}; margin-bottom: .35rem; }}
    .job-card:hover {{ box-shadow: 0 4px 14px rgba(15,23,42,.09); }}
    .job-title {{ font-size: 1.08rem; font-weight: 700; color: {TEXTO}; margin: 0 0 .15rem 0; }}
    .job-company {{ color: {TEXTO_2}; font-size: .9rem; font-weight: 500; }}
    .job-meta {{ color: {TEXTO_2}; font-size: .85rem; margin: .45rem 0; display: flex; flex-wrap: wrap; gap: .25rem 1.1rem; }}
    .job-salary {{ color: {ROJO}; font-weight: 700; }}
    .job-salary.none {{ color: {TEXTO_2}; font-weight: 500; font-style: italic; }}
    .job-summary {{ color: #334155; font-size: .87rem; line-height: 1.45; margin: .35rem 0 .5rem 0; }}

    .badge {{ display: inline-block; padding: .14rem .55rem; border-radius: 999px; font-size: .74rem; font-weight: 600;
        margin: 0 .3rem .3rem 0; border: 1px solid {BORDE}; background: #F1F5F9; color: {TEXTO}; white-space: nowrap; }}
    .badge-portal {{ background: {ROJO}; color: #fff; border-color: {ROJO}; }}
    .badge-gold {{ background: #FFF8DB; border-color: {ORO}; color: #6B5500; }}
    .badge-warn {{ background: #FEF2F2; border-color: #FCA5A5; color: #991B1B; }}
    .badge-ok {{ background: #F0FDF4; border-color: #86EFAC; color: #166534; }}
    .badge-mode {{ background: #F8FAFC; color: {TEXTO_2}; }}

    /* Tarjetas de portal */
    .portal-card {{ background: {CARD}; border: 1px solid {BORDE}; border-radius: 12px; padding: 1rem 1.15rem .6rem 1.15rem;
        box-shadow: 0 1px 3px rgba(15,23,42,.05); min-height: 150px; border-top: 3px solid {ORO}; }}
    .portal-name {{ font-weight: 700; font-size: 1.02rem; color: {TEXTO}; }}
    .portal-domain {{ color: {ROJO}; font-size: .78rem; font-weight: 600; }}
    .portal-spec {{ color: {TEXTO_2}; font-size: .84rem; margin: .4rem 0 .45rem 0; line-height: 1.35; }}
    .portal-filters {{ font-size: .72rem; color: {TEXTO_2}; }}
    .section-title {{ font-size: 1.05rem; font-weight: 700; color: {TEXTO}; border-left: 4px solid {ROJO};
        padding-left: .6rem; margin: 1.1rem 0 .7rem 0; }}

    .context-box {{ background: #FFFBEB; border: 1px solid {ORO}; border-radius: 10px; padding: .7rem 1rem;
        font-size: .87rem; color: {TEXTO}; margin-bottom: .6rem; }}

    /* Botones */
    .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"], .stLinkButton > a[kind="primary"] {{
        background-color: {ROJO}; border-color: {ROJO}; color: #fff; }}
    .stButton > button[kind="primary"]:hover, .stLinkButton > a[kind="primary"]:hover {{
        background-color: #8E1116; border-color: #8E1116; color: #fff; }}
    .stButton > button[kind="secondary"]:hover {{ border-color: {ROJO}; color: {ROJO}; }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{ gap: .3rem; border-bottom: 1px solid {BORDE}; }}
    .stTabs [data-baseweb="tab"] {{ padding: .5rem 1rem; font-weight: 600; }}
    .stTabs [aria-selected="true"] {{ color: {ROJO} !important; }}
    .stTabs [data-baseweb="tab-highlight"] {{ background-color: {ROJO}; }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{ background-color: {CARD}; border-right: 1px solid {BORDE}; }}
    section[data-testid="stSidebar"] .stExpander {{ border-color: {BORDE}; }}
    section[data-testid="stSidebar"] details[open] > summary {{ border-left: 3px solid {ORO}; }}
    .sidebar-brand {{ font-weight: 750; font-size: 1.05rem; color: {TEXTO}; }}
    .sidebar-brand span {{ color: {ROJO}; }}

    .footer {{ color: {TEXTO_2}; font-size: .78rem; text-align: center; margin-top: 2rem; }}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Estado de sesión
# ---------------------------------------------------------------------------
st.session_state.setdefault("favoritos", {})        # ID -> dict de la oferta
st.session_state.setdefault("resultados", None)     # DataFrame de la última búsqueda
st.session_state.setdefault("avisos", [])
st.session_state.setdefault("ultima_busqueda", None)
st.session_state.setdefault("pagina", 1)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
EXPORT_COLUMNS = ["Título", "Empresa", "Ubicación", "Salario", "Modalidad", "Contrato", "Jornada",
                  "Etiquetas_Internacionales", "Idiomas", "Portal", "Fecha", "Enlace", "Descripción"]


def export_frame(df: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in EXPORT_COLUMNS if c in df.columns]
    out = df[cols].copy()
    if "Fecha" in out:
        out["Fecha"] = pd.to_datetime(out["Fecha"], errors="coerce").dt.strftime("%d/%m/%Y").fillna("")
    return out


def to_excel_bytes(df: pd.DataFrame, sheet: str = "Ofertas") -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        export_frame(df).to_excel(writer, index=False, sheet_name=sheet)
        ws = writer.sheets[sheet]
        widths = {"A": 45, "B": 28, "C": 28, "D": 22, "E": 18, "F": 18, "G": 18, "H": 45, "I": 25,
                  "J": 18, "K": 12, "L": 50, "M": 80}
        for col, w in widths.items():
            ws.column_dimensions[col].width = w
        ws.freeze_panes = "A2"
    return buffer.getvalue()


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return export_frame(df).to_csv(index=False, sep=";").encode("utf-8-sig")


def fmt_eur(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.0f} €".replace(",", ".")


def fmt_fecha(value) -> str:
    ts = pd.to_datetime(value, errors="coerce")
    if pd.isna(ts):
        return "Fecha no indicada"
    days = (pd.Timestamp(datetime.now()).normalize() - ts.normalize()).days
    if days <= 0:
        return "Hoy"
    if days == 1:
        return "Ayer"
    if days < 31:
        return f"Hace {days} días"
    return ts.strftime("%d/%m/%Y")


def clean_summary(text: str, limit: int = 320) -> str:
    text = re.sub(r"[#*_`>\[\]\\|]+", " ", text or "")
    text = re.sub(r"\(https?://[^)]+\)", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].rsplit(" ", 1)[0] + "…" if len(text) > limit else text


def badge_class(badge: str) -> str:
    if badge == BADGE_REQUIERE:
        return "badge badge-warn"
    if badge in (BADGE_SIN_HOMOLOGACION, BADGE_TRAMITE):
        return "badge badge-ok"
    if badge in (BADGE_VISADO, BADGE_INTERNACIONAL, BADGE_NOMADA):
        return "badge badge-gold"
    return "badge"


def kpi(label: str, value: str, sub: str = "", gold: bool = False) -> str:
    return (f'<div class="kpi{" gold" if gold else ""}"><div class="kpi-label">{html.escape(label)}</div>'
            f'<div class="kpi-value">{html.escape(value)}</div><div class="kpi-sub">{html.escape(sub)}</div></div>')


def toggle_favorite(job: dict) -> None:
    favs = st.session_state["favoritos"]
    if job["ID"] in favs:
        favs.pop(job["ID"])
    else:
        favs[job["ID"]] = job


def style_figure(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=50, b=10),
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(color=TEXTO, family="Inter, Segoe UI, sans-serif", size=12),
        title_font=dict(size=15, color=TEXTO),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, x=0),
    )
    fig.update_xaxes(gridcolor="#EEF2F6", zeroline=False)
    fig.update_yaxes(gridcolor="#EEF2F6", zeroline=False)
    return fig


# ---------------------------------------------------------------------------
# Cabecera
# ---------------------------------------------------------------------------
st.markdown(
    """
<div class="es-header">
  <div class="es-flag-strip"></div>
  <div class="es-header-body">
    <div class="es-emblem">🇪🇸</div>
    <div>
      <h1>Buscador de <span>Empleo España</span></h1>
      <p>Panel unificado de ofertas de empleo · Indeed, LinkedIn, Glassdoor y APIs abiertas en vivo ·
         13 portales españoles y europeos · Movilidad internacional, visado y homologación de títulos</p>
    </div>
  </div>
</div>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar — filtros
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="es-flag-strip"></div>', unsafe_allow_html=True)
    st.markdown('<p class="sidebar-brand">🇪🇸 Empleo <span>España</span> · Filtros</p>', unsafe_allow_html=True)

    with st.expander("🔍 Puesto y área profesional", expanded=True):
        keyword = st.text_input(
            "Palabra clave / Cargo",
            placeholder="Ej.: Ingeniero Civil, BIM, Administrativo…",
            help="Ejemplos: Ingeniero Civil, BIM, Administrativo, Desarrollador, Profesor, Atención al Cliente",
        )
        area = st.selectbox("Área / Sector profesional", get_areas())
        if area != TODAS_AREAS:
            st.caption("💡 Sugerencias: " + " · ".join(get_area_keywords(area)))

    with st.expander("📍 Ubicación", expanded=True):
        comunidad = st.selectbox("Comunidad Autónoma", get_comunidades())
        provincia = st.selectbox("Provincia", get_provincias(comunidad), key=f"prov_{comunidad}")
        com_efectiva = comunidad if comunidad != TODA_ESPANA else (get_comunidad_de_provincia(provincia) or TODA_ESPANA)
        ciudad = st.selectbox("Ciudad / Municipio", get_ciudades(com_efectiva, provincia),
                              key=f"ciudad_{comunidad}_{provincia}", disabled=provincia == TODAS)
        ciudad_libre = st.text_input("Otro municipio (opcional)", placeholder="Escribe cualquier municipio…",
                                     help="Tiene prioridad sobre la ciudad seleccionada arriba.")
        incluir_remotas = st.checkbox("Incluir ofertas 100% remotas sin ubicación fija", value=True)

    with st.expander("💶 Salario (bruto anual)", expanded=False):
        salario_label = st.selectbox("Salario mínimo anual", list(SALARY_OPTIONS.keys()))
        solo_con_salario = st.checkbox("Mostrar solo ofertas con salario publicado")

    with st.expander("📑 Contrato y modalidad", expanded=False):
        modalidad = st.selectbox("Modalidad", MODALIDAD_OPTIONS)
        contrato = st.selectbox("Tipo de contrato", CONTRATO_OPTIONS)
        jornada = st.selectbox("Jornada", JORNADA_OPTIONS)
        experiencia = st.selectbox("Experiencia mínima requerida", EXPERIENCIA_OPTIONS)
        fecha_label = st.selectbox("Fecha de publicación", list(FECHA_OPTIONS.keys()))
        incluir_no_especificado = st.checkbox(
            "Incluir ofertas sin contrato/jornada especificados", value=True,
            help="Muchas ofertas no indican contrato o jornada. Desactívalo para un filtrado estricto.")

    with st.expander("🛂 Movilidad Internacional, Visado y Titulación", expanded=False):
        visado = st.radio("Situación de visado / permiso de trabajo", VISADO_OPTIONS)
        titulo = st.radio("Requisito de titulación / homologación", TITULO_OPTIONS)
        idiomas = st.multiselect("Idiomas de la oferta", IDIOMA_OPTIONS)
        if visado != VISADO_TODOS:
            st.caption("🔁 Se añadirá automáticamente un bloque booleano a la búsqueda en vivo: "
                       f"`{build_search_term(keyword, area, visado, titulo)}`")

    with st.expander("⚙️ Fuentes de búsqueda en vivo", expanded=False):
        fuentes = st.multiselect(
            "Portales (python-jobspy)",
            options=["indeed", "linkedin", "glassdoor"],
            default=["indeed", "linkedin", "glassdoor"],
            format_func=lambda s: SITE_LABELS[s],
        )
        incluir_apis = st.checkbox("Incluir APIs abiertas (Remotive / Arbeitnow)", value=True)
        resultados_por_portal = st.slider("Resultados por portal", 10, 60, 25, step=5,
                                          help="Más resultados = búsqueda más lenta (LinkedIn limita peticiones).")

    buscar = st.button("🔎 Buscar ofertas en vivo", type="primary", width="stretch")
    if st.button("🧹 Limpiar resultados", width="stretch"):
        st.session_state["resultados"] = None
        st.session_state["avisos"] = []
        st.session_state["ultima_busqueda"] = None
        st.rerun()
    st.caption("Los resultados se guardan en caché 30 minutos. Los filtros de salario, contrato, "
               "visado y titulación se aplican al instante sobre los resultados.")

# ---------------------------------------------------------------------------
# Parámetros derivados
# ---------------------------------------------------------------------------
search_location = get_search_location(comunidad, provincia, ciudad, ciudad_libre)
location_terms = get_location_terms(comunidad, provincia, ciudad, ciudad_libre)
hours_old = FECHA_OPTIONS[fecha_label]
salario_min = SALARY_OPTIONS[salario_label]
jobspy_job_type = {
    "Prácticas / Beca": "internship",
    "Autónomo / Freelance": "contract",
    "Temporal": "contract",
}.get(contrato) or {"Media Jornada": "parttime", "Jornada Completa": "fulltime"}.get(jornada)

# ---------------------------------------------------------------------------
# Ejecución de la búsqueda en vivo
# ---------------------------------------------------------------------------
if buscar:
    if not fuentes and not incluir_apis:
        st.warning("Selecciona al menos una fuente de búsqueda en ⚙️ Fuentes de búsqueda en vivo.")
    else:
        with st.spinner(f"Buscando «{build_search_term(keyword, area, visado, titulo)}» en {search_location}… "
                        "(puede tardar hasta un minuto)"):
            df_res, avisos = run_live_search(
                keyword=keyword.strip(),
                area=area,
                location=search_location,
                visado=visado,
                titulo=titulo,
                hours_old=hours_old,
                is_remote=modalidad == "Teletrabajo (Remoto)",
                job_type=jobspy_job_type,
                results_wanted=resultados_por_portal,
                sites=tuple(fuentes),
                include_open_apis=incluir_apis,
            )
        st.session_state["resultados"] = df_res
        st.session_state["avisos"] = avisos
        st.session_state["pagina"] = 1
        st.session_state["ultima_busqueda"] = {
            "término": build_search_term(keyword, area, visado, titulo),
            "ubicación": search_location,
            "hora": datetime.now().strftime("%H:%M"),
        }


# ---------------------------------------------------------------------------
# Filtros posteriores sobre los resultados
# ---------------------------------------------------------------------------
def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df
    mask = pd.Series(True, index=df.index)

    # Ubicación
    if location_terms:
        terms = [normalize(t) for t in location_terms]
        ubic = df["Ubicación"].fillna("").map(normalize)
        loc_mask = ubic.map(lambda u: any(t in u for t in terms))
        if incluir_remotas:
            loc_mask |= (df["Modalidad"] == "Teletrabajo (Remoto)") & ubic.str.contains(
                r"remot|spain|espana|europe|worldwide|anywhere|^$", regex=True)
        mask &= loc_mask

    # Salario
    if solo_con_salario:
        mask &= df["Salario_Anual"].notna()
    if salario_min:
        sal = df["Salario_Max"].fillna(df["Salario_Anual"])
        # Las ofertas sin salario se mantienen salvo que se pida "solo con salario publicado"
        mask &= (sal >= salario_min) | (sal.isna() & (not solo_con_salario))

    # Modalidad
    if modalidad != "Todos":
        mask &= df["Modalidad"] == modalidad

    # Contrato / Jornada
    if contrato != "Todos":
        m = df["Contrato"] == contrato
        if incluir_no_especificado:
            m |= df["Contrato"] == "No especificado"
        mask &= m
    if jornada != "Todas":
        m = df["Jornada"] == jornada
        if incluir_no_especificado:
            m |= df["Jornada"] == "No especificada"
        mask &= m

    # Experiencia, visado, titulación e idiomas (clasificador)
    mask &= mask_experiencia(df, experiencia)
    mask &= mask_visado(df, visado)
    mask &= mask_titulo(df, titulo)
    mask &= mask_idiomas(df, idiomas)

    # Área profesional (solo si el usuario escribió además una palabra clave)
    if area != TODAS_AREAS and keyword.strip() and area in JOB_AREAS:
        stems = JOB_AREAS[area]["match"]
        text = (df["Título"].fillna("") + " " + df["Descripción"].fillna("").str[:600]).map(normalize)
        area_mask = text.map(lambda t: any(s in t for s in stems))
        if area_mask.any():
            mask &= area_mask
    return df[mask]


df_all = st.session_state["resultados"]
df = apply_filters(df_all) if df_all is not None else pd.DataFrame()

# Avisos de fuentes
if st.session_state["avisos"]:
    with st.expander(f"Estado de las fuentes ({len(st.session_state['avisos'])} avisos)", expanded=False):
        for aviso in st.session_state["avisos"]:
            st.write(aviso)

# ---------------------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------------------
total = len(df)
con_salario = df["Salario_Anual"].dropna() if not df.empty else pd.Series(dtype=float)
media_sal = con_salario.mean() if not con_salario.empty else None
n_visado = int((df["_visa"] | df["_relocation"]).sum()) if not df.empty else 0
n_remoto = int(df["Modalidad"].isin(["Teletrabajo (Remoto)", "Híbrido"]).sum()) if not df.empty else 0
total_bruto = len(df_all) if df_all is not None else 0

k1, k2, k3, k4 = st.columns(4)
k1.markdown(kpi("Ofertas encontradas", f"{total:,}".replace(",", "."),
                f"de {total_bruto} extraídas en vivo" if total_bruto else "Pulsa «Buscar ofertas en vivo»"),
            unsafe_allow_html=True)
k2.markdown(kpi("Salario medio publicado", fmt_eur(media_sal),
                f"{len(con_salario)} ofertas con salario" if total else "bruto anual", gold=True), unsafe_allow_html=True)
k3.markdown(kpi("Señales de visado / relocation", str(n_visado),
                f"{(n_visado / total * 100):.0f}% del total" if total else "detectadas por el clasificador"),
            unsafe_allow_html=True)
k4.markdown(kpi("Remotas / híbridas", str(n_remoto),
                f"{(n_remoto / total * 100):.0f}% del total" if total else "teletrabajo total o parcial", gold=True),
            unsafe_allow_html=True)
st.write("")

# ---------------------------------------------------------------------------
# Pestañas
# ---------------------------------------------------------------------------
n_favs = len(st.session_state["favoritos"])
tab1, tab2, tab3, tab4 = st.tabs([
    "📋 Listado de Ofertas (En Vivo)",
    "🌐 Lanzador Multi-Portal (13 Portales de España)",
    "📊 Análisis del Mercado",
    f"⭐ Favoritas ({n_favs})",
])


def render_job_card(job: dict, key_prefix: str) -> None:
    badges = [f'<span class="badge badge-portal">{html.escape(str(job.get("Portal", "")))}</span>']
    modalidad_txt = job.get("Modalidad") or "Presencial"
    badges.append(f'<span class="badge badge-mode">{html.escape(modalidad_txt)}</span>')
    for b in [b for b in str(job.get("Etiquetas_Internacionales") or "").split(" | ") if b]:
        badges.append(f'<span class="{badge_class(b)}">{html.escape(b)}</span>')

    salario = str(job.get("Salario") or "No publicado")
    sal_cls = "job-salary none" if salario == "No publicado" else "job-salary"
    meta = [
        f"📍 {html.escape(str(job.get('Ubicación') or 'España'))}",
        f'<span class="{sal_cls}">💶 {html.escape(salario)}</span>',
        f"🗓️ {fmt_fecha(job.get('Fecha'))}",
    ]
    if job.get("Contrato") and job["Contrato"] != "No especificado":
        meta.append(f"📑 {html.escape(job['Contrato'])}")
    if job.get("Jornada") and job["Jornada"] != "No especificada":
        meta.append(f"⏱️ {html.escape(job['Jornada'])}")
    if job.get("Idiomas"):
        meta.append(f"🗣️ {html.escape(job['Idiomas'])}")
    summary = clean_summary(str(job.get("Descripción") or ""))

    st.markdown(
        f"""<div class="job-card">
  <div class="job-title">{html.escape(str(job.get('Título', '')))}</div>
  <div class="job-company">🏢 {html.escape(str(job.get('Empresa', '')))}</div>
  <div class="job-meta">{''.join(f'<span>{m}</span>' for m in meta)}</div>
  <div>{''.join(badges)}</div>
  {f'<div class="job-summary">{html.escape(summary)}</div>' if summary else ''}
</div>""",
        unsafe_allow_html=True,
    )
    c1, c2, c3 = st.columns([1.2, 1.2, 4])
    c1.link_button("📨 Ver y postular", str(job.get("Enlace") or "#"), type="primary", width="stretch")
    is_fav = job["ID"] in st.session_state["favoritos"]
    c2.button("★ Quitar de favoritas" if is_fav else "☆ Guardar favorita", key=f"{key_prefix}_{job['ID']}",
              on_click=toggle_favorite, args=(job,), width="stretch")
    st.write("")


# ---- Pestaña 1: listado ----------------------------------------------------
with tab1:
    if df_all is None:
        st.info("👈 Configura los filtros en la barra lateral y pulsa **«🔎 Buscar ofertas en vivo»** para "
                "consultar Indeed España, LinkedIn, Glassdoor y APIs abiertas en tiempo real.\n\n"
                "Mientras tanto, puedes usar la pestaña **🌐 Lanzador Multi-Portal** para abrir búsquedas "
                "ya filtradas en los 13 principales portales de empleo de España y Europa.")
    elif df_all.empty:
        st.warning("No se han podido obtener ofertas en vivo para esta búsqueda. Prueba con una palabra clave "
                   "más general, otra ubicación o usa el 🌐 Lanzador Multi-Portal.")
    else:
        ub = st.session_state["ultima_busqueda"] or {}
        st.markdown(
            f'<div class="context-box">🔎 Búsqueda: <b>{html.escape(ub.get("término", ""))}</b> · '
            f'📍 {html.escape(ub.get("ubicación", ""))} · 🕒 {html.escape(ub.get("hora", ""))} · '
            f'<b>{total}</b> de {total_bruto} ofertas cumplen los filtros actuales</div>',
            unsafe_allow_html=True,
        )
        ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.3, 1.3, 1, 1])
        vista = ctrl1.radio("Vista", ["🗂️ Tarjetas", "📑 Tabla"], horizontal=True, label_visibility="collapsed")
        orden = ctrl2.selectbox("Ordenar por", ["Más recientes", "Mayor salario", "Empresa (A-Z)",
                                                "Señales de visado primero"], label_visibility="collapsed")
        if not df.empty:
            ctrl3.download_button("⬇️ Excel (.xlsx)", to_excel_bytes(df), file_name="ofertas_empleo_espana.xlsx",
                                  mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                  width="stretch")
            ctrl4.download_button("⬇️ CSV", to_csv_bytes(df), file_name="ofertas_empleo_espana.csv",
                                  mime="text/csv", width="stretch")

        if df.empty:
            st.warning("Ninguna oferta cumple los filtros actuales. Relaja los filtros de salario, contrato, "
                       "visado o titulación (se aplican sobre los resultados ya extraídos).")
        else:
            if orden == "Mayor salario":
                df_sorted = df.sort_values("Salario_Anual", ascending=False, na_position="last")
            elif orden == "Empresa (A-Z)":
                df_sorted = df.sort_values("Empresa", key=lambda s: s.map(normalize))
            elif orden == "Señales de visado primero":
                df_sorted = df.assign(_score=df["_visa"].astype(int) * 2 + df["_relocation"].astype(int)
                                      + df["_nomada"].astype(int)).sort_values(["_score", "Fecha"], ascending=False)
            else:
                df_sorted = df.sort_values("Fecha", ascending=False, na_position="last")

            if vista == "📑 Tabla":
                table = df_sorted[["Título", "Empresa", "Ubicación", "Salario", "Modalidad", "Contrato",
                                   "Etiquetas_Internacionales", "Idiomas", "Portal", "Fecha", "Enlace"]]
                st.dataframe(
                    table,
                    hide_index=True,
                    width="stretch",
                    height=min(620, 38 + 35 * len(table)),
                    column_config={
                        "Enlace": st.column_config.LinkColumn("Enlace", display_text="Abrir oferta ↗"),
                        "Fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                        "Etiquetas_Internacionales": st.column_config.TextColumn("Etiquetas internacionales", width="large"),
                        "Título": st.column_config.TextColumn("Título", width="large"),
                    },
                )
            else:
                n_pages = max(1, -(-len(df_sorted) // PAGE_SIZE))
                st.session_state["pagina"] = min(st.session_state["pagina"], n_pages)
                start = (st.session_state["pagina"] - 1) * PAGE_SIZE
                for job in df_sorted.iloc[start:start + PAGE_SIZE].to_dict("records"):
                    render_job_card(job, "fav_list")
                if n_pages > 1:
                    p1, p2, p3 = st.columns([1, 2, 1])
                    if p1.button("← Anterior", disabled=st.session_state["pagina"] <= 1, width="stretch"):
                        st.session_state["pagina"] -= 1
                        st.rerun()
                    p2.markdown(f"<div style='text-align:center;color:{TEXTO_2};padding-top:.45rem'>"
                                f"Página {st.session_state['pagina']} de {n_pages}</div>", unsafe_allow_html=True)
                    if p3.button("Siguiente →", disabled=st.session_state["pagina"] >= n_pages, width="stretch"):
                        st.session_state["pagina"] += 1
                        st.rerun()

# ---- Pestaña 2: lanzador multi-portal --------------------------------------
with tab2:
    ctx = SearchContext(
        keyword=keyword.strip() or (get_area_keywords(area)[0] if area != TODAS_AREAS else ""),
        location=search_location,
        provincia=provincia if provincia != TODAS else "",
        nuts=get_nuts_code(com_efectiva) if com_efectiva != TODA_ESPANA else None,
        modalidad=modalidad,
        contrato=contrato,
        jornada=jornada,
        hours_old=hours_old,
        visado=visado,
        titulo=titulo,
        idiomas=idiomas,
    )
    resumen = [f"🔎 <b>{html.escape(ctx.keyword or 'Todas las ofertas')}</b>", f"📍 {html.escape(search_location)}"]
    if modalidad != "Todos":
        resumen.append(f"🏠 {html.escape(modalidad)}")
    if contrato != "Todos":
        resumen.append(f"📑 {html.escape(contrato)}")
    if hours_old:
        resumen.append(f"🗓️ {html.escape(fecha_label)}")
    if visado != VISADO_TODOS:
        resumen.append(f"🛂 {html.escape(ctx.mobility_terms or visado)}")
    st.markdown(f'<div class="context-box">Filtros inyectados en las URLs: {" · ".join(resumen)}</div>',
                unsafe_allow_html=True)
    st.caption("Cada portal admite un conjunto distinto de filtros en la URL; debajo de cada tarjeta se indica "
               "qué filtros se han aplicado. Los enlaces se abren en una pestaña nueva.")

    for categoria, portales in portals_by_category(ctx).items():
        st.markdown(f'<div class="section-title">{html.escape(categoria)}</div>', unsafe_allow_html=True)
        for i in range(0, len(portales), 3):
            cols = st.columns(3)
            for col, portal in zip(cols, portales[i:i + 3]):
                with col:
                    filtros = ", ".join(portal.applied_filters) or "búsqueda general"
                    st.markdown(
                        f"""<div class="portal-card">
  <div class="portal-name">{portal.icon} {html.escape(portal.name)}</div>
  <div class="portal-domain">{html.escape(portal.domain)}</div>
  <div class="portal-spec">{html.escape(portal.specialty)}</div>
  <div class="portal-filters">✅ Filtros aplicados: {html.escape(filtros)}</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                    st.link_button(f"🔎 Abrir búsqueda filtrada en {portal.name}", portal.url,
                                   type="primary" if categoria != CATEGORIES[1] else "secondary", width="stretch")
                    st.write("")

# ---- Pestaña 3: análisis ---------------------------------------------------
with tab3:
    if df.empty:
        st.info("Los gráficos se generan a partir de los resultados de la búsqueda en vivo. "
                "Realiza una búsqueda para ver el análisis del mercado.")
    else:
        g1, g2 = st.columns(2)
        por_portal = df["Portal"].value_counts().reset_index()
        por_portal.columns = ["Portal", "Ofertas"]
        fig = px.bar(por_portal, x="Portal", y="Ofertas", title="Ofertas por portal", text="Ofertas",
                     color_discrete_sequence=[ROJO])
        fig.update_traces(textposition="outside", cliponaxis=False)
        g1.plotly_chart(style_figure(fig), width="stretch")

        top_emp = df[df["Empresa"] != "Empresa confidencial"]["Empresa"].value_counts().head(10).reset_index()
        top_emp.columns = ["Empresa", "Ofertas"]
        fig = px.bar(top_emp.sort_values("Ofertas"), x="Ofertas", y="Empresa", orientation="h",
                     title="Top 10 empresas contratando", text="Ofertas", color_discrete_sequence=[ORO])
        fig.update_traces(textposition="outside", cliponaxis=False, marker_line_color="#C9A100", marker_line_width=1)
        g2.plotly_chart(style_figure(fig), width="stretch")

        g3, g4 = st.columns(2)
        ubic = (df["Ubicación"].fillna("España").str.split(",").str[0].str.strip()
                .replace({"": "España"}).value_counts().head(12).reset_index())
        ubic.columns = ["Ubicación", "Ofertas"]
        fig = px.bar(ubic.sort_values("Ofertas"), x="Ofertas", y="Ubicación", orientation="h",
                     title="Distribución por localidad (top 12)", text="Ofertas", color_discrete_sequence=[ROJO])
        fig.update_traces(textposition="outside", cliponaxis=False)
        g3.plotly_chart(style_figure(fig, 400), width="stretch")

        req = pd.Series(
            ["Requiere homologación / colegiación" if r else "Homologación en trámite aceptada" if t
             else "Sin homologación requerida" if s else "No especificado"
             for r, t, s in zip(df["_requiere"], df["_tramite"], df["_sin_homol"])]
        ).value_counts().reset_index()
        req.columns = ["Requisito", "Ofertas"]
        fig = px.pie(req, names="Requisito", values="Ofertas", hole=.55, title="Requisitos de titulación",
                     color="Requisito", color_discrete_map={
                         "Requiere homologación / colegiación": ROJO,
                         "Homologación en trámite aceptada": "#D9545A",
                         "Sin homologación requerida": ORO,
                         "No especificado": "#CBD5E1"})
        fig.update_traces(textinfo="percent+value")
        g4.plotly_chart(style_figure(fig, 400), width="stretch")

        g5, g6 = st.columns(2)
        movilidad = pd.DataFrame({
            "Señal": ["Patrocinio de visado", "Relocation / internacional", "Nómada digital", "Remoto / híbrido"],
            "Ofertas": [int(df["_visa"].sum()), int(df["_relocation"].sum()), int(df["_nomada"].sum()),
                        int(df["Modalidad"].isin(["Teletrabajo (Remoto)", "Híbrido"]).sum())],
        })
        fig = px.bar(movilidad, x="Señal", y="Ofertas", title="Señales de movilidad internacional", text="Ofertas",
                     color="Señal", color_discrete_sequence=[ROJO, ORO, "#7A0F14", "#C9A100"])
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False)
        g5.plotly_chart(style_figure(fig), width="stretch")

        sal = df["Salario_Anual"].dropna()
        if len(sal) >= 2:
            fig = px.histogram(sal, nbins=min(20, max(5, len(sal) // 2)), title="Distribución salarial (bruto anual)",
                               color_discrete_sequence=[ORO])
            fig.update_traces(marker_line_color=ROJO, marker_line_width=1)
            fig.update_layout(showlegend=False, xaxis_title="€ / año", yaxis_title="Ofertas")
            fig.add_vline(x=sal.median(), line_dash="dash", line_color=ROJO,
                          annotation_text=f"Mediana {fmt_eur(sal.median())}", annotation_position="top")
            g6.plotly_chart(style_figure(fig), width="stretch")
        else:
            mod = df["Modalidad"].replace("", "Presencial").value_counts().reset_index()
            mod.columns = ["Modalidad", "Ofertas"]
            fig = px.pie(mod, names="Modalidad", values="Ofertas", hole=.55, title="Modalidad de trabajo",
                         color_discrete_sequence=PALETTE_SEQ)
            g6.plotly_chart(style_figure(fig), width="stretch")
            g6.caption("No hay suficientes ofertas con salario publicado para mostrar la distribución salarial.")

# ---- Pestaña 4: favoritas --------------------------------------------------
with tab4:
    favs = st.session_state["favoritos"]
    if not favs:
        st.info("Aún no has guardado ofertas. Pulsa **☆ Guardar favorita** en cualquier tarjeta del listado. "
                "Las favoritas se conservan durante la sesión actual del navegador.")
    else:
        df_favs = pd.DataFrame(list(favs.values()))
        f1, f2, f3, _ = st.columns([1, 1, 1, 3])
        f1.download_button("⬇️ Exportar Excel", to_excel_bytes(df_favs, "Favoritas"),
                           file_name="ofertas_favoritas.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           type="primary", width="stretch")
        f2.download_button("⬇️ Exportar CSV", to_csv_bytes(df_favs), file_name="ofertas_favoritas.csv",
                           mime="text/csv", width="stretch")
        if f3.button("🗑️ Vaciar favoritas", width="stretch"):
            st.session_state["favoritos"] = {}
            st.rerun()
        st.write("")
        for job in list(favs.values()):
            render_job_card(job, "fav_tab")

st.markdown(
    '<div class="footer">Buscador de Empleo España · Datos obtenidos de fuentes públicas en tiempo real '
    '(python-jobspy, Remotive, Arbeitnow). Las etiquetas de visado y homologación se generan automáticamente '
    'por reglas de texto y son orientativas: verifica siempre las condiciones en la oferta original.</div>',
    unsafe_allow_html=True,
)
