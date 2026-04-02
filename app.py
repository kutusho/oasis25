from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(
    page_title="Oasis Live '25 Dashboard",
    page_icon="🎸",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
      .stApp {
        background:
          radial-gradient(circle at top left, rgba(250, 204, 21, 0.12), transparent 26%),
          radial-gradient(circle at top right, rgba(244, 114, 182, 0.08), transparent 22%),
          linear-gradient(180deg, #f8f3e8 0%, #ffffff 28%, #f6f1e8 100%);
      }
      .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
      }
      .hero {
        border-radius: 26px;
        padding: 1.6rem 1.8rem;
        background: linear-gradient(135deg, #111111 0%, #2b1d11 55%, #4b3419 100%);
        color: white;
        box-shadow: 0 18px 50px rgba(0, 0, 0, 0.16);
        margin-bottom: 1rem;
      }
      .hero h1 {
        margin: 0;
        font-size: 2.35rem;
        line-height: 1.05;
      }
      .hero p {
        margin: 0.65rem 0 0 0;
        font-size: 1rem;
        color: rgba(255, 255, 255, 0.82);
        max-width: 70ch;
      }
      .section-label {
        font-size: 0.82rem;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        color: #7c5b2b;
        margin-bottom: 0.35rem;
        font-weight: 700;
      }
      .note {
        color: #6b7280;
        font-size: 0.92rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


BASE_DIR = Path(__file__).resolve().parent
DATA_CANDIDATES = [
    BASE_DIR / "data" / "oasis_live_25.csv",
    BASE_DIR / "oasis_live_25.csv",
]


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    for candidate in DATA_CANDIDATES:
        if candidate.exists():
            df = pd.read_csv(candidate, parse_dates=["date"])
            break
    else:
        raise FileNotFoundError("No se encontró oasis_live_25.csv en data/ ni en la raíz del proyecto.")

    df.columns = [c.strip() for c in df.columns]

    text_columns = [
        "city",
        "country_or_constituent_country",
        "sovereign_country",
        "venue",
        "residency_key",
        "attendance_scope_note",
        "gross_estimation_note",
        "setlist_variant",
        "setlist",
        "source_tour_dates_attendance_url",
        "source_tour_financials_url",
        "source_setlist_url",
    ]

    for col in text_columns:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    df["setlist_song_count"] = (
        df["setlist"]
        .fillna("")
        .apply(lambda value: len([item.strip() for item in value.split("|") if item.strip()]))
    )
    df["gross_estimated_usd_m"] = df["gross_estimated_usd_per_concert"] / 1_000_000
    return df


def currency_millions(value: float) -> str:
    return f"${value / 1_000_000:,.1f}M"


def filter_data(
    df: pd.DataFrame,
    date_range: tuple[pd.Timestamp, pd.Timestamp],
    countries: list[str],
    cities: list[str],
    variants: list[str],
) -> pd.DataFrame:
    start_date, end_date = date_range
    mask = df["date"].between(pd.Timestamp(start_date), pd.Timestamp(end_date))

    if countries:
        mask &= df["sovereign_country"].isin(countries)
    if cities:
        mask &= df["city"].isin(cities)
    if variants:
        mask &= df["setlist_variant"].isin(variants)

    return df.loc[mask].copy()


def build_city_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("city", as_index=False)
        .agg(
            conciertos=("concert_id", "count"),
            asistencia_promedio=("attendance_estimated_per_concert", "mean"),
            recaudacion_promedio=("gross_estimated_usd_per_concert", "mean"),
        )
        .sort_values("asistencia_promedio", ascending=False)
    )


def build_variant_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("setlist_variant", as_index=False)
        .agg(
            conciertos=("concert_id", "count"),
            canciones_promedio=("setlist_song_count", "mean"),
            asistencia_promedio=("attendance_estimated_per_concert", "mean"),
        )
        .sort_values("conciertos", ascending=False)
    )


df = load_data()

st.markdown(
    """
    <div class="hero">
      <h1>Oasis Live '25 Dashboard</h1>
      <p>
        Un tablero interactivo para explorar la gira por fecha, ciudad, país, asistencia estimada,
        recaudación estimada y variantes de setlist.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="note">
      La recaudación incluida en este proyecto es <strong>estimada</strong>. En el CSV disponible no hay
      valores reportados públicamente para todas las fechas, así que la interpretación debe hacerse con
      ese criterio metodológico en mente.
    </div>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown("## Filtros")

min_date = df["date"].min().date()
max_date = df["date"].max().date()

selected_dates = st.sidebar.date_input(
    "Rango de fechas",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if len(selected_dates) != 2:
    st.sidebar.warning("Selecciona un rango de dos fechas.")
    st.stop()

country_options = sorted(df["sovereign_country"].dropna().unique().tolist())
selected_countries = st.sidebar.multiselect(
    "Países",
    options=country_options,
    default=country_options,
)

city_pool = df[df["sovereign_country"].isin(selected_countries)] if selected_countries else df
city_options = sorted(city_pool["city"].dropna().unique().tolist())
selected_cities = st.sidebar.multiselect(
    "Ciudades",
    options=city_options,
    default=city_options,
)

variant_pool = df[df["city"].isin(selected_cities)] if selected_cities else df
variant_options = sorted(variant_pool["setlist_variant"].dropna().unique().tolist())
selected_variants = st.sidebar.multiselect(
    "Variantes de setlist",
    options=variant_options,
    default=variant_options,
)

top_n = st.sidebar.slider("Top N ciudades", min_value=5, max_value=15, value=10, step=1)
ranking_metric = st.sidebar.selectbox(
    "Métrica para ranking de ciudades",
    options=[
        "Asistencia promedio",
        "Recaudación estimada promedio",
        "Número de conciertos",
    ],
)

filtered = filter_data(
    df,
    date_range=(pd.Timestamp(selected_dates[0]), pd.Timestamp(selected_dates[1])),
    countries=selected_countries,
    cities=selected_cities,
    variants=selected_variants,
)

if filtered.empty:
    st.warning("No hay datos con los filtros seleccionados. Ajusta los filtros para continuar.")
    st.stop()

city_summary = build_city_summary(filtered)
variant_summary = build_variant_summary(filtered)

total_concerts = int(filtered.shape[0])
unique_cities = int(filtered["city"].nunique())
unique_countries = int(filtered["sovereign_country"].nunique())
total_attendance = int(filtered["attendance_estimated_per_concert"].sum())
avg_attendance = float(filtered["attendance_estimated_per_concert"].mean())
avg_gross = float(filtered["gross_estimated_usd_per_concert"].mean())
total_gross = float(filtered["gross_estimated_usd_per_concert"].sum())
avg_song_count = float(filtered["setlist_song_count"].mean())

pearson_corr = float(
    filtered["attendance_estimated_per_concert"].corr(filtered["gross_estimated_usd_per_concert"], method="pearson")
)
spearman_corr = float(
    filtered["attendance_estimated_per_concert"].rank().corr(
        filtered["gross_estimated_usd_per_concert"].rank(),
        method="pearson",
    )
)

metric_col1, metric_col2, metric_col3, metric_col4, metric_col5, metric_col6 = st.columns(6)
metric_col1.metric("Conciertos", f"{total_concerts}")
metric_col2.metric("Ciudades", f"{unique_cities}")
metric_col3.metric("Países", f"{unique_countries}")
metric_col4.metric("Asistencia total", f"{total_attendance:,.0f}")
metric_col5.metric("Asistencia promedio", f"{avg_attendance:,.0f}")
metric_col6.metric("Gross estimado total", currency_millions(total_gross))

st.markdown("---")

tab_overview, tab_corr, tab_setlists, tab_data = st.tabs(
    ["Resumen", "Correlación", "Setlists", "Datos"]
)

with tab_overview:
    st.markdown('<div class="section-label">Resumen visual</div>', unsafe_allow_html=True)
    left, right = st.columns(2)

    attendance_timeline = (
        filtered.sort_values("date")
        .groupby("date", as_index=False)
        .agg(asistencia=("attendance_estimated_per_concert", "sum"))
    )
    gross_timeline = (
        filtered.sort_values("date")
        .groupby("date", as_index=False)
        .agg(recaudacion=("gross_estimated_usd_per_concert", "sum"))
    )

    with left:
        fig = px.line(
            attendance_timeline,
            x="date",
            y="asistencia",
            markers=True,
            title="Evolución de la asistencia estimada",
        )
        fig.update_layout(
            template="plotly_white",
            height=420,
            margin=dict(l=20, r=20, t=60, b=20),
            yaxis_title="Asistencia",
            xaxis_title="Fecha",
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption(
            "La serie temporal muestra cómo se distribuye la asistencia estimada a lo largo de la gira y ayuda a identificar picos por fecha."
        )

    with right:
        fig = px.line(
            gross_timeline,
            x="date",
            y="recaudacion",
            markers=True,
            title="Evolución de la recaudación estimada",
        )
        fig.update_layout(
            template="plotly_white",
            height=420,
            margin=dict(l=20, r=20, t=60, b=20),
            yaxis_title="Recaudación estimada (USD)",
            xaxis_title="Fecha",
        )
        fig.update_yaxes(tickprefix="$", tickformat=",.0f")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption(
            "Esta vista permite comparar los cambios de recaudación por fecha. En este proyecto, la recaudación es una estimación derivada del precio promedio del boleto."
        )

    st.markdown('<div class="section-label">Ciudades</div>', unsafe_allow_html=True)
    if ranking_metric == "Asistencia promedio":
        city_rank = city_summary.sort_values("asistencia_promedio", ascending=False).head(top_n)
        x_col = "asistencia_promedio"
        title = f"Top {top_n} ciudades por asistencia promedio"
        x_label = "Asistencia promedio"
    elif ranking_metric == "Recaudación estimada promedio":
        city_rank = city_summary.sort_values("recaudacion_promedio", ascending=False).head(top_n)
        x_col = "recaudacion_promedio"
        title = f"Top {top_n} ciudades por recaudación estimada promedio"
        x_label = "Recaudación estimada promedio (USD)"
    else:
        city_rank = city_summary.sort_values("conciertos", ascending=False).head(top_n)
        x_col = "conciertos"
        title = f"Top {top_n} ciudades por número de conciertos"
        x_label = "Conciertos"

    fig = px.bar(
        city_rank.sort_values(x_col, ascending=True),
        x=x_col,
        y="city",
        orientation="h",
        title=title,
        text_auto=".2s" if x_col != "conciertos" else True,
        color=x_col,
        color_continuous_scale="Magma",
    )
    fig.update_layout(
        template="plotly_white",
        height=520,
        margin=dict(l=20, r=20, t=60, b=20),
        xaxis_title=x_label,
        yaxis_title="Ciudad",
        coloraxis_showscale=False,
    )
    if x_col in {"recaudacion_promedio"}:
        fig.update_xaxes(tickprefix="$", tickformat=",.0f")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption(
        "El ranking de ciudades resume dónde se concentraron más fechas, más asistencia o mayor recaudación estimada, según la métrica elegida en la barra lateral."
    )

with tab_corr:
    st.markdown('<div class="section-label">Relación entre asistencia y recaudación</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.metric("Pearson", f"{pearson_corr:.3f}")
    c2.metric("Spearman", f"{spearman_corr:.3f}")

    corr_matrix = filtered[
        [
            "attendance_estimated_per_concert",
            "gross_estimated_usd_per_concert",
            "setlist_song_count",
            "shows_in_city_residency",
        ]
    ].corr()

    heatmap = px.imshow(
        corr_matrix,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Matriz de correlación",
    )
    heatmap.update_layout(template="plotly_white", height=420, margin=dict(l=20, r=20, t=60, b=20))
    st.plotly_chart(heatmap, use_container_width=True, config={"displayModeBar": False})
    st.caption(
        "La correlación de asistencia y recaudación debe interpretarse con cautela, porque la recaudación estimada está construida a partir de la asistencia y un precio medio de referencia."
    )

    scatter_color = "city" if filtered["city"].nunique() <= 8 else "sovereign_country"
    scatter = px.scatter(
        filtered,
        x="attendance_estimated_per_concert",
        y="gross_estimated_usd_per_concert",
        color=scatter_color,
        hover_data={
            "date": True,
            "venue": True,
            "city": True,
            "setlist_variant": True,
            "attendance_estimated_per_concert": ":,.0f",
            "gross_estimated_usd_per_concert": ":,.0f",
        },
        title="Asistencia estimada vs. recaudación estimada",
    )

    if filtered.shape[0] >= 2:
        x = filtered["attendance_estimated_per_concert"].to_numpy()
        y = filtered["gross_estimated_usd_per_concert"].to_numpy()
        slope, intercept = np.polyfit(x, y, 1)
        x_line = np.linspace(x.min(), x.max(), 100)
        y_line = slope * x_line + intercept
        scatter.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name="Tendencia lineal",
                line=dict(color="black", dash="dash"),
            )
        )

    scatter.update_layout(
        template="plotly_white",
        height=520,
        margin=dict(l=20, r=20, t=60, b=20),
        xaxis_title="Asistencia estimada por concierto",
        yaxis_title="Recaudación estimada (USD)",
    )
    scatter.update_yaxes(tickprefix="$", tickformat=",.0f")
    st.plotly_chart(scatter, use_container_width=True, config={"displayModeBar": False})
    st.markdown(
        "Si la correlación es positiva y elevada, ello sugiere una relación directa entre la asistencia estimada y la recaudación estimada; en caso contrario, otras variables como el precio del boleto o la capacidad del recinto podrían tener un peso relativo mayor."
    )

with tab_setlists:
    st.markdown('<div class="section-label">Variantes de setlist</div>', unsafe_allow_html=True)
    left, right = st.columns([1.1, 0.9])

    with left:
        fig = px.bar(
            variant_summary.sort_values("conciertos", ascending=True),
            x="conciertos",
            y="setlist_variant",
            orientation="h",
            title="Frecuencia de variantes de setlist",
            text="conciertos",
            color="conciertos",
            color_continuous_scale="Purples",
        )
        fig.update_layout(
            template="plotly_white",
            height=520,
            margin=dict(l=20, r=20, t=60, b=20),
            xaxis_title="Número de conciertos",
            yaxis_title="Variante",
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption(
            "La distribución de setlists permite identificar qué variantes se repiten con mayor frecuencia y cuáles aparecen como excepciones puntuales."
        )

    with right:
        song_fig = px.box(
            filtered,
            x="setlist_variant",
            y="setlist_song_count",
            points="all",
            title="Cantidad de canciones por variante de setlist",
        )
        song_fig.update_layout(
            template="plotly_white",
            height=520,
            margin=dict(l=20, r=20, t=60, b=20),
            xaxis_title="Variante de setlist",
            yaxis_title="Número de canciones",
        )
        st.plotly_chart(song_fig, use_container_width=True, config={"displayModeBar": False})
        st.caption(
            "Esta comparación resume la longitud de cada variante y ayuda a detectar si alguna fecha tuvo un repertorio sensiblemente distinto."
        )

    st.dataframe(
        variant_summary.assign(
            canciones_promedio=lambda frame: frame["canciones_promedio"].round(1),
            asistencia_promedio=lambda frame: frame["asistencia_promedio"].round(0).astype(int),
        ),
        use_container_width=True,
        hide_index=True,
    )

with tab_data:
    st.markdown('<div class="section-label">Datos filtrados</div>', unsafe_allow_html=True)
    st.dataframe(filtered, use_container_width=True, height=520)

    csv_bytes = filtered.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Descargar CSV filtrado",
        data=csv_bytes,
        file_name="oasis_live_25_filtrado.csv",
        mime="text/csv",
    )
