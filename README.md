# 🇪🇸 Buscador de Empleo España

Panel web en **Streamlit** para buscar ofertas de empleo en España desde un solo sitio. Puedes filtrar por área profesional, salario, ubicación (Comunidad Autónoma → Provincia → Municipio), condiciones del contrato y **movilidad internacional**: patrocinio de visado, relocation, nómada digital y homologación de títulos extranjeros.

## ✨ Funcionalidades

| Módulo | Descripción |
|---|---|
| **Capa 1 – Búsqueda en vivo** | Usa `python-jobspy` con `country_indeed='Spain'` para buscar en **Indeed España**, **LinkedIn** y **Glassdoor**, y consulta las APIs abiertas **Remotive** y **Arbeitnow** (filtradas para España o remoto). Cada fuente se ejecuta en paralelo con su propio timeout y la caché dura 30 min. |
| **Consulta booleana automática** | Si activas un filtro de visado o relocation, la app lanza además una búsqueda complementaria del tipo `cargo ("visa sponsorship" OR "patrocinio de visado" OR "permiso de trabajo")`. |
| **Clasificador internacional** | Reglas en español e inglés que detectan visado, relocation, nómada digital, homologación (sin requisito, en trámite u obligatoria/colegiación), idiomas, modalidad, contrato, jornada y experiencia. Con eso genera los badges 🛂 🎓 ⚠️ 🌍. |
| **Capa 2 – Lanzador multi-portal** | Enlaces de búsqueda ya filtrados para **13 portales**: InfoJobs, Indeed, LinkedIn, Infoempleo, Tecnoempleo, Jooble, Randstad, Adecco, Turijobs, Trabajos.com, Monster, Empléate (SEPE) y EURES (filtra por región NUTS-2 e idioma). |
| **Análisis del mercado** | Gráficos Plotly: ofertas por portal, empresas que más contratan, localidades, requisitos de titulación, señales de movilidad y distribución salarial. |
| **Favoritas** | Guardas ofertas durante la sesión y las exportas a Excel o CSV. |
| **Exportación** | Los resultados filtrados se descargan en `.xlsx` y `.csv` (separador `;`, compatible con Excel en español). |

## 📁 Estructura

```
buscador-empleo-espana/
├── app.py                          # App Streamlit: layout, CSS, filtros, pestañas
├── data/
│   ├── spain_locations.py          # 17 CC.AA. + Ceuta y Melilla, 50 provincias, municipios principales
│   └── job_categories.py           # Áreas profesionales, keywords y opciones de filtros
├── services/
│   ├── international_tagger.py     # Clasificador de visado, homologación, idiomas, contrato…
│   ├── scraper.py                  # Búsqueda agregada (jobspy + APIs) con caché y manejo de errores
│   └── portal_links.py             # Generador de URLs parametrizadas (13 portales)
├── .streamlit/config.toml          # Tema (rojo #AA151B)
├── requirements.txt
├── runtime.txt                     # python-3.11
└── README.md
```

## 🖥️ Ejecutar en local

Necesitas Python 3.10 o superior (se recomienda 3.11).

```bash
git clone https://github.com/<tu-usuario>/buscador-empleo-espana.git
```

```bash
cd buscador-empleo-espana
```

```bash
python -m venv .venv && source .venv/bin/activate
```

(En Windows: `.venv\Scripts\activate`)

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

La app se abre en `http://localhost:8501`.

## 🚀 Publicar gratis en Streamlit Community Cloud

### 1. Subir el proyecto a GitHub

1. Crea un repositorio **público** en <https://github.com/new> llamado, por ejemplo, `buscador-empleo-espana`. No lo inicialices con README.
2. Desde la carpeta del proyecto, ejecuta:

```bash
git init
```

```bash
git add .
```

```bash
git commit -m "Buscador de Empleo España"
```

```bash
git branch -M main
```

```bash
git remote add origin https://github.com/<tu-usuario>/buscador-empleo-espana.git
```

```bash
git push -u origin main
```

### 2. Desplegar

1. Entra en <https://share.streamlit.io> e inicia sesión con tu cuenta de GitHub.
2. Pulsa **Create app → Deploy a public app from GitHub**.
3. Rellena el formulario:
   - **Repository:** `<tu-usuario>/buscador-empleo-espana`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. En **Advanced settings**, elige **Python 3.11**.
5. Pulsa **Deploy**. La primera instalación tarda unos 2–4 minutos.
6. Tu app quedará en una URL del tipo `https://<nombre>.streamlit.app`.

Cada `git push` a `main` vuelve a desplegar la app automáticamente.

## ⚠️ Limitaciones conocidas

- **Bloqueos anti-bot:** Indeed, LinkedIn y Glassdoor limitan las peticiones automáticas, sobre todo si vienen de IPs de nube como Streamlit Cloud. Cuando una fuente falla o tarda demasiado, la app lo muestra en «Estado de las fuentes» y sigue con las demás. Si notas bloqueos frecuentes, baja «Resultados por portal» o desmarca Glassdoor. El **Lanzador multi-portal** funciona siempre, porque solo genera enlaces.
- **URLs de los portales:** cada portal acepta filtros distintos en la URL y puede cambiar su formato sin avisar. Las tarjetas indican qué filtros se han aplicado. Algunos portales (InfoJobs, Tecnoempleo, Trabajos.com) usan IDs internos para las provincias; en esos casos la ubicación se añade como palabra clave. Si un portal cambia su formato, basta con editar su función en `services/portal_links.py`.
- **Clasificador orientativo:** las etiquetas de visado y homologación se generan con reglas de texto. Pueden fallar en ambos sentidos, así que confirma siempre las condiciones en la oferta original.
- **Salarios:** se anualizan con estas equivalencias: mensual × 12, por hora × 1.760, diario × 220. Si el portal no publica salario, se intenta extraerlo de la descripción.
- **Favoritas:** se guardan en `st.session_state` y se pierden al cerrar o recargar la pestaña. Expórtalas antes.

## 🛠️ Personalización

- **Añadir municipios:** edita la lista de la provincia en `data/spain_locations.py`. La capital siempre va en la primera posición.
- **Añadir áreas profesionales:** agrega una entrada en `JOB_AREAS` (`data/job_categories.py`) con `keywords`, `match` y `search_term`.
- **Ajustar el clasificador:** las expresiones regulares están agrupadas al principio de `services/international_tagger.py` (`RE_VISA`, `RE_REQUIERE`, etc.) y trabajan sobre texto en minúsculas y sin tildes.
- **Añadir un portal:** crea una función `_mi_portal(ctx) -> (url, filtros_aplicados)` y regístrala en `PORTALS`, dentro de `services/portal_links.py`.

## 📄 Licencia

MIT. Úsalo, adáptalo y compártelo libremente.
