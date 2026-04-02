# Oasis Live '25 Dashboard

Dashboard interactivo en Streamlit para explorar el dataset de la gira *Oasis Live '25*.

## Qué incluye

- filtros por fecha, país, ciudad y variante de setlist
- métricas principales de asistencia y recaudación
- series temporales
- ranking de ciudades
- correlación entre asistencia y recaudación
- exploración de variantes de setlist
- descarga del subconjunto filtrado

## Estructura

- `app.py`: dashboard principal de Streamlit
- `data/oasis_live_25.csv`: dataset usado por la app
- `oasis.ipynb`: notebook de análisis exploratorio
- `requirements.txt`: dependencias del proyecto
- `.streamlit/config.toml`: configuración visual de Streamlit

## Cómo correrlo localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Cómo desplegarlo en Streamlit Cloud

1. Sube este repositorio a GitHub.
2. En Streamlit Community Cloud, crea una nueva app desde ese repositorio.
3. Selecciona `app.py` como archivo principal.
4. Verifica que `requirements.txt` esté en la raíz del repo.

## Nota metodológica

La recaudación incluida en el dashboard es estimada. En el CSV disponible no hay gross reportado público para todas las fechas, así que la interpretación debe hacerse con ese criterio.
