"""
Dashboard de Gestión de Consumo de Papel — Concejo de Bogotá D.C.
Ejecutar:  streamlit run app.py
"""
from __future__ import annotations

from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import procesamiento as proc
import toner as tn

# ----------------------------------------------------------------------------
# Configuración y estilos
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Gestión de Consumo de Papel", page_icon="📄",
                   layout="wide", initial_sidebar_state="expanded")

AZUL_OSC = "#0B2A5B"
AZUL = "#1F4E8C"        # papel carta
AZUL_CLARO = "#8DB8F0"  # papel oficio
VERDE = "#2E9E48"
ROJO = "#D64545"
GRIS_TXT = "#5B6B82"
FUENTE = "Segoe UI, Roboto, Helvetica, Arial, sans-serif"

st.markdown(f"""
<style>
  .stApp {{ background:#EEF2F7; }}
  .block-container {{ padding-top:1rem; padding-bottom:1rem; max-width:100%; }}
  header[data-testid="stHeader"] {{ background:transparent; height:0; }}
  section[data-testid="stSidebar"] {{ background:#F7F9FC; border-right:1px solid #DCE3EC; }}

  /* Encabezado */
  .hdr {{ background:linear-gradient(90deg,{AZUL_OSC} 0%,#123E7C 100%); color:#fff;
          border-radius:10px; padding:14px 24px; display:flex; align-items:center;
          justify-content:space-between; margin-bottom:10px; }}
  .hdr .ent {{ font-size:20px; font-weight:600; line-height:1.1; letter-spacing:.5px;
               border-right:1px solid rgba(255,255,255,.4); padding-right:22px; margin-right:22px; }}
  .hdr .tit {{ font-size:26px; font-weight:700; }}
  .hdr .sub {{ font-size:13px; opacity:.85; margin-top:2px; }}
  .hdr .der {{ text-align:right; font-size:13px; opacity:.9; }}

  /* Pestañas */
  div[data-baseweb="tab-list"] {{ gap:4px; background:#123E7C; padding:4px 8px; border-radius:8px; }}
  button[data-baseweb="tab"] {{ color:#fff !important; padding:6px 18px !important; border-radius:6px; }}
  button[data-baseweb="tab"][aria-selected="true"] {{ background:#fff !important; color:{AZUL_OSC} !important; font-weight:600; }}
  div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {{ display:none; }}

  /* Tarjetas */
  .card {{ background:#fff; border:1px solid #DCE3EC; border-radius:10px; padding:12px 16px;
           box-shadow:0 1px 2px rgba(16,42,90,.05); height:100%; }}
  .card h4 {{ margin:0 0 6px 0; font-size:15px; color:{AZUL_OSC}; font-weight:700; }}
  .card .h4sub {{ font-size:12px; color:{GRIS_TXT}; margin-top:-4px; }}
  div[data-testid="stVerticalBlockBorderWrapper"] {{ background:#fff; border-radius:10px !important;
           border-color:#DCE3EC !important; }}
  .seccion {{ font-size:16px; font-weight:700; color:{AZUL_OSC}; margin:0 0 2px 2px; }}
  .seccion-sub {{ font-size:12px; color:{GRIS_TXT}; margin:-2px 0 4px 2px; }}

  .kpi {{ background:#fff; border:1px solid #DCE3EC; border-radius:10px; padding:12px 16px;
          min-height:124px; gap:6px; display:flex; flex-direction:column; justify-content:space-between;
          box-shadow:0 1px 2px rgba(16,42,90,.05); }}
  .kpi .top {{ display:flex; gap:10px; align-items:center; }}
  .kpi .ico {{ font-size:24px; line-height:1; }}
  .kpi .lbl {{ font-size:14px; font-weight:600; color:{AZUL_OSC}; line-height:1.2;
               white-space:normal; overflow-wrap:break-word; }}
  .kpi .val {{ font-size:34px; font-weight:700; color:#111; line-height:1; white-space:nowrap; }}
  .kpi .var {{ font-size:12.5px; color:{GRIS_TXT}; white-space:normal; }}
  .up {{ color:{VERDE}; font-weight:700; }}  .down {{ color:{ROJO}; font-weight:700; }}
  .quote {{ background:#E4ECF7; border-radius:10px; min-height:124px; height:100%; display:flex; align-items:center;
            justify-content:center; text-align:center; font-style:italic; font-size:20px; line-height:1.35;
            color:{AZUL_OSC}; padding:10px 28px; font-family:Georgia,serif; }}

  /* Pestañas (versiones recientes de Streamlit) */
  .stTabs [role="tab"] {{ padding:8px 14px; }}
  .stTabs [role="tab"] p {{ font-size:15px; }}

  table.proy {{ width:100%; border-collapse:collapse; font-size:14px; margin-top:6px; }}
  table.proy th {{ background:#E9EEF5; color:{AZUL_OSC}; padding:8px 6px; font-weight:600; text-align:center;
                   font-size:12.5px; line-height:1.25; }}
  table.proy td {{ padding:10px 6px; text-align:center; border-bottom:1px solid #EEF1F5; white-space:nowrap; }}
  table.proy td:first-child {{ text-align:left; }}
  .nota {{ background:#EAF1FB; border-radius:8px; padding:8px 10px; font-size:12px; color:{AZUL_OSC}; margin-top:8px; }}

  .alerta {{ border-radius:8px; padding:10px 12px; margin-bottom:10px; line-height:1.45; display:flex; gap:10px;
             align-items:flex-start; font-size:12.5px; }}
  .alerta b {{ font-size:13.5px; }}
  .alerta .ic {{ font-size:22px; line-height:1; }}
  .a-rojo {{ background:#FDECEC; border:1px solid #F3B6B6; }}
  .a-amar {{ background:#FFF6DB; border:1px solid #F2D27A; }}
  .a-verde {{ background:#EAF6EC; border:1px solid #A9D8B1; }}
  .a-azul {{ background:#EAF1FB; border:1px solid #B9CFEE; }}
  .badge {{ display:inline-block; padding:3px 14px; border-radius:5px; font-weight:700;
            font-size:12px; color:#fff; }}
  .side-foot {{ text-align:center; color:{AZUL_OSC}; margin-top:24px; font-size:13px; }}

  /* ---------------- Carga de archivo (barra lateral) ---------------- */
  .up-hdr {{ display:flex; align-items:center; gap:12px; margin:6px 0 12px; }}
  .up-hdr .ic {{ width:40px; height:40px; border-radius:10px; flex-shrink:0;
                 background:linear-gradient(135deg,{AZUL_OSC} 0%,{AZUL} 100%); color:#fff;
                 display:flex; align-items:center; justify-content:center; font-size:20px;
                 box-shadow:0 3px 8px rgba(11,42,91,.25); }}
  .up-hdr .t {{ font-weight:700; color:{AZUL_OSC}; font-size:16px; line-height:1.15; }}
  .up-hdr .s {{ font-size:12px; color:{GRIS_TXT}; margin-top:2px; }}

  section[data-testid="stSidebar"] [data-testid="stFileUploader"] section,
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {{
      background:linear-gradient(180deg,#FFFFFF 0%,#F3F7FD 100%);
      border:2px dashed #A9C1E3; border-radius:14px; padding:22px 14px 18px;
      display:flex; flex-direction:column; align-items:center; justify-content:center;
      text-align:center; gap:12px; transition:all .2s ease; cursor:pointer; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]:hover {{
      border-color:{AZUL}; background:#EEF4FC; box-shadow:0 0 0 4px rgba(31,78,140,.10); }}

  /* Instrucciones: icono + texto en español */
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] {{
      display:flex; flex-direction:column; align-items:center; margin:0; padding:0; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] > * {{ display:none !important; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"]::before {{
      content:"📊"; font-size:34px; line-height:1; width:62px; height:62px; border-radius:50%;
      background:#E3ECF8; display:flex; align-items:center; justify-content:center; margin-bottom:10px; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"]::after {{
      content:"Arrastra aquí tu archivo Excel\\A .xlsx · .xlsm · máx. 200 MB"; white-space:pre-line;
      font-size:13px; font-weight:600; color:{AZUL_OSC}; line-height:1.6; }}

  /* Botón "Seleccionar archivo" */
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {{
      background:linear-gradient(90deg,{AZUL_OSC} 0%,{AZUL} 100%) !important; border:none !important;
      border-radius:8px !important; padding:7px 20px !important; min-height:0 !important;
      font-size:0 !important; color:#fff !important; box-shadow:0 2px 6px rgba(11,42,91,.25);
      transition:transform .15s ease, box-shadow .15s ease; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button * {{ display:none !important; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button::after {{
      content:"⬆  Seleccionar archivo"; font-size:13.5px; font-weight:600; color:#fff; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button:hover {{
      transform:translateY(-1px); box-shadow:0 4px 10px rgba(11,42,91,.30); }}

  /* Archivo ya cargado */
  section[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] {{
      background:#EAF6EC; border:1px solid #A9D8B1; border-radius:10px; padding:8px 10px; margin-top:8px; }}
  section[data-testid="stSidebar"] [data-testid="stFileUploaderFileName"] {{
      color:{AZUL_OSC}; font-weight:600; }}
  .up-ok {{ display:flex; align-items:center; gap:8px; background:#fff; border:1px solid #DCE3EC;
            border-left:4px solid {VERDE}; border-radius:8px; padding:8px 10px; margin-top:8px;
            font-size:12.5px; color:{AZUL_OSC}; }}
  .up-hint {{ font-size:11.5px; color:{GRIS_TXT}; text-align:center; margin-top:8px; }}
  .up-hint code {{ background:#E3ECF8; color:{AZUL_OSC}; padding:1px 5px; border-radius:4px; font-size:11px; }}
  .up-sep {{ height:1px; background:#DCE3EC; margin:16px 0 6px; }}

  /* Selector de vista (Papel / Tóner) */
  .st-key-vista div[role="radiogroup"] {{ display:flex; flex-wrap:nowrap; gap:4px; background:#E3ECF8;
      padding:4px; border-radius:10px; }}
  .st-key-vista div[role="radiogroup"] label {{ flex:1; justify-content:center; margin:0 !important;
      padding:7px 6px; border-radius:8px; cursor:pointer; transition:background .15s ease; }}
  .st-key-vista div[role="radiogroup"] label > div:first-child {{ display:none; }}
  .st-key-vista div[role="radiogroup"] label p {{ font-size:13px; font-weight:600; color:{AZUL_OSC}; }}
  .st-key-vista div[role="radiogroup"] label:hover {{ background:#D3E1F3; }}
  .st-key-vista div[role="radiogroup"] label:has(input:checked) {{ background:{AZUL_OSC};
      box-shadow:0 2px 6px rgba(11,42,91,.25); }}
  .st-key-vista div[role="radiogroup"] label:has(input:checked) p {{ color:#fff; }}

  /* Tóner: barras de nivel en tablas HTML */
  .nivel {{ display:flex; align-items:center; gap:8px; }}
  .nivel .bar {{ flex:1; height:8px; background:#E6EAF0; border-radius:4px; overflow:hidden; min-width:60px; }}
  .nivel .bar span {{ display:block; height:100%; border-radius:4px; }}
  .nivel b {{ min-width:38px; text-align:right; font-size:13px; }}
  table.tn {{ width:100%; border-collapse:collapse; font-size:13px; }}
  table.tn th {{ background:#E9EEF5; color:{AZUL_OSC}; padding:7px 6px; font-weight:600; font-size:12px; text-align:left; }}
  table.tn td {{ padding:7px 6px; border-bottom:1px solid #EEF1F5; vertical-align:middle; }}
  table.tn td.num {{ text-align:right; white-space:nowrap; }}
  table.tn .ip {{ font-size:11px; color:{GRIS_TXT}; }}
</style>
""", unsafe_allow_html=True)


_n_fig = [0]


def _clave():
    _n_fig[0] += 1
    return f"fig_{_n_fig[0]}"


def mostrar_fig(fig, alto=280, leyenda=True):
    fig.update_layout(height=alto, margin=dict(l=8, r=12, t=34 if leyenda else 10, b=8),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family=FUENTE, size=12, color="#24324A"),
                      hoverlabel=dict(bgcolor="#fff", font_size=12),
                      legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                                  traceorder="normal", font=dict(size=12)),
                      )
    if fig.layout.uniformtext.mode is None:  # cada gráfico puede definir el suyo
        fig.update_layout(uniformtext=dict(minsize=10, mode="hide"))
    cfg = {"displayModeBar": False}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg, key=_clave())
    except TypeError:  # versiones anteriores de Streamlit
        st.plotly_chart(fig, use_container_width=True, config=cfg, key=_clave())


def mostrar_tabla(df, **kw):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kw)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kw)


def fmt(n, dec=0):
    if n is None or (isinstance(n, float) and (np.isnan(n) or np.isinf(n))):
        return "—"
    s = f"{n:,.{dec}f}" if dec else f"{round(n):,}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_r(n):
    """Resmas: muestra un decimal solo si lo tiene (459,5 / 165)."""
    return fmt(n, 1) if n % 1 else fmt(n)


def fmt_var(v, sufijo="vs. mes anterior", invertir=False):
    if v is None:
        return "<span class='var'>Sin comparativo</span>"
    if round(v) == 0:
        return f"<span class='var'><b>= 0%</b> {sufijo}</span>"
    sube = v > 0
    clase = ("down" if sube else "up") if invertir else ("up" if sube else "down")
    flecha = "▲" if sube else "▼"
    return f"<span class='{clase}'>{flecha} {fmt(abs(v))}%</span> <span class='var'>{sufijo}</span>"


def kpi(col, icono, titulo, valor, pie_html):
    col.markdown(f"""<div class="kpi"><div class="top"><div class="ico">{icono}</div>
        <div class="lbl">{titulo}</div></div><div class="val">{valor}</div>
        <div class="var">{pie_html}</div></div>""", unsafe_allow_html=True)


def titulo(texto, sub=None):
    st.markdown(f"<div class='seccion'>{texto}</div>" +
                (f"<div class='seccion-sub'>{sub}</div>" if sub else ""), unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Gráficos
# ----------------------------------------------------------------------------
MES_CORTO = {"Enero": "Ene", "Febrero": "Feb", "Marzo": "Mar", "Abril": "Abr", "Mayo": "May",
             "Junio": "Jun", "Julio": "Jul", "Agosto": "Ago", "Septiembre": "Sep",
             "Octubre": "Oct", "Noviembre": "Nov", "Diciembre": "Dic"}


def mes_corto(serie: pd.Series) -> pd.Series:
    return serie.map(lambda m: " ".join(MES_CORTO.get(p, p) for p in str(m).split()))


def _marcas(maximo: float, n: int = 4) -> list:
    """Marcas 'redondas' del eje (0, 10, 20… / 0, 25, 50…) hasta cubrir `maximo`."""
    bruto = max(maximo, 1) / n
    base = 10 ** np.floor(np.log10(bruto))
    paso = next(m * base for m in (1, 2, 2.5, 5, 10) if m * base >= bruto)
    return list(np.arange(0, maximo + paso, paso))


def fig_tendencia(men: pd.DataFrame):
    """Barras carta/oficio con su valor encima y la línea de casos en una franja aparte, arriba,
    para que las etiquetas no se monten unas sobre otras."""
    x = mes_corto(men["mes"])
    n = len(men)
    tam = 12 if n <= 6 else 11 if n <= 9 else 10  # letra más pequeña con muchos meses
    etiqueta = dict(textposition="outside", textangle=0, constraintext="none", cliponaxis=False)
    fig = go.Figure()
    fig.add_bar(x=x, y=men["carta"], name="Papel carta", marker_color=AZUL,
                text=men["carta"].map(fmt_r), textfont=dict(size=tam, color=AZUL_OSC),
                hovertemplate="%{x}<br>Papel carta: %{y} resmas<extra></extra>", **etiqueta)
    fig.add_bar(x=x, y=men["oficio"], name="Papel oficio", marker_color=AZUL_CLARO,
                text=men["oficio"].map(fmt_r), textfont=dict(size=tam, color="#4A78B5"),
                hovertemplate="%{x}<br>Papel oficio: %{y} resmas<extra></extra>", **etiqueta)
    fig.add_scatter(x=x, y=men["casos"], name="Casos", yaxis="y2", mode="lines+markers+text",
                    line=dict(color=VERDE, width=2.5), marker=dict(size=7),
                    text=men["casos"], textposition="top center", cliponaxis=False,
                    textfont=dict(color=VERDE, size=tam),
                    hovertemplate="%{x}<br>Casos: %{y}<extra></extra>")

    # Barras en el 58% inferior del gráfico (más espacio para su etiqueta)...
    ymax = max(men[["carta", "oficio"]].max().max() * 1.75, 1)
    # ...y la línea de casos en la franja del 68% al 88% de la altura.
    cmin, cmax = float(men["casos"].min()), float(men["casos"].max())
    total = (cmax - cmin) / 0.20 if cmax > cmin else max(cmax, 1) * 2
    lo = cmin - 0.68 * total
    fig.update_layout(barmode="group", bargap=0.22, bargroupgap=0.06,
                      uniformtext=dict(mode=False),
                      xaxis=dict(tickangle=0, type="category"),
                      yaxis=dict(title="Resmas", range=[0, ymax], gridcolor="#E6EAF0",
                                 tickvals=_marcas(ymax / 1.75)),
                      yaxis2=dict(title="Casos", overlaying="y", side="right", showgrid=False,
                                  showticklabels=False, zeroline=False, range=[lo, lo + total]))
    return fig


def fig_donut(carta, oficio):
    total = carta + oficio
    fig = go.Figure(go.Pie(labels=["Papel carta", "Papel oficio"], values=[carta, oficio],
                           hole=0.64, marker=dict(colors=[AZUL, AZUL_CLARO],
                                                  line=dict(color="#fff", width=2)),
                           sort=False, textinfo="none", domain=dict(x=[0.02, 0.98], y=[0.02, 0.98]),
                           hovertemplate="%{label}: %{value} resmas (%{percent})<extra></extra>"))
    fig.add_annotation(text=f"<span style='font-size:24px'><b>{fmt_r(total)}</b></span>"
                            f"<br>resmas<br>entregadas", showarrow=False, font=dict(size=12))
    fig.update_layout(showlegend=False)
    return fig


def leyenda_donut(carta, oficio):
    total = carta + oficio or 1
    html = "<div style='padding-top:40px'>"
    for nombre, val, color in [("Papel carta", carta, AZUL), ("Papel oficio", oficio, AZUL_CLARO)]:
        html += (f"<div style='display:flex;gap:10px;margin:0 0 22px 0'><div style='min-width:16px;height:16px;"
                 f"background:{color};border-radius:3px;margin-top:2px'></div><div style='font-size:14px'>"
                 f"{nombre}<br><b style='font-size:16px'>{fmt_r(val)}</b> "
                 f"<span style='color:{GRIS_TXT}'>({fmt(val / total * 100)}%)</span></div></div>")
    return html + "</div>"


def fig_barras_h(df: pd.DataFrame, etiqueta: str):
    """Barras horizontales apiladas carta + oficio con el total al final (estilo Top 5)."""
    d = df.iloc[::-1]
    fig = go.Figure()
    comunes = dict(orientation="h", textposition="inside", insidetextanchor="middle", textangle=0,
                   cliponaxis=False)
    fig.add_bar(y=d[etiqueta], x=d["carta"], name="Papel carta", marker_color=AZUL,
                text=d["carta"].map(lambda v: fmt_r(v) if v else ""), textfont=dict(color="#fff"),
                hovertemplate="%{y}<br>Papel carta: %{x} resmas<extra></extra>", **comunes)
    fig.add_bar(y=d[etiqueta], x=d["oficio"], name="Papel oficio", marker_color=AZUL_CLARO,
                text=d["oficio"].map(lambda v: fmt_r(v) if v else ""), textfont=dict(color=AZUL_OSC),
                hovertemplate="%{y}<br>Papel oficio: %{x} resmas<extra></extra>", **comunes)
    fig.add_scatter(y=d[etiqueta], x=d["total"], mode="text", showlegend=False, cliponaxis=False,
                    text=d["total"].map(lambda v: f"  <b>{fmt_r(v)}</b>"),
                    textposition="middle right", hoverinfo="skip")
    xmax = d["total"].max() * 1.15
    fig.update_layout(barmode="stack", bargap=0.38,
                      xaxis=dict(visible=False, range=[0, max(xmax, 1)]),
                      yaxis=dict(ticksuffix="   ", automargin=True))
    return fig


def fig_gauge(dias, maximo, color):
    finito = bool(np.isfinite(dias))
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=dias if finito else maximo,
        number=dict(font=dict(size=26, color=AZUL_OSC), valueformat=",.0f",
                    suffix="" if finito else "+"),
        gauge=dict(axis=dict(range=[0, maximo], visible=False), bar=dict(color=color, thickness=1),
                   bgcolor="#E6EAF0", borderwidth=0, shape="angular"),
        domain=dict(x=[0, 1], y=[0, 1])))
    fig.update_layout(height=130, margin=dict(l=18, r=18, t=12, b=0), paper_bgcolor="rgba(0,0,0,0)",
                      separators=",.", font=dict(family=FUENTE))
    return fig


def fig_evolucion(evo: pd.DataFrame):
    fig = go.Figure()
    for col, color, relleno in [("Papel carta", AZUL, "rgba(31,78,140,.18)"),
                                ("Papel oficio", AZUL_CLARO, "rgba(141,184,240,.35)")]:
        fig.add_scatter(x=evo["fecha"], y=evo[col], name=col, mode="lines",
                        line=dict(color=color, width=2.5, shape="hv"), fill="tozeroy",
                        fillcolor=relleno,
                        hovertemplate="%{x|%d/%m/%Y}<br>" + col + ": %{y} resmas<extra></extra>")
    fig.update_layout(yaxis=dict(title="Resmas disponibles", gridcolor="#E6EAF0", rangemode="tozero"),
                      xaxis=dict(gridcolor="#E6EAF0", tickformat="%d/%m", dtick="M1", tickangle=0))
    return fig


# ----------------------------------------------------------------------------
# Carga de archivo
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Leyendo archivo…")
def cargar(contenido: bytes):
    d = proc.leer_excel(contenido)
    return d.entregas, d.ingreso_carta, d.ingreso_oficio


@st.cache_data(show_spinner="Leyendo archivo de tóner…")
def cargar_toner(contenido: bytes):
    d = tn.leer_excel(contenido)
    return d.impresoras, d.lecturas, d.cortes


def encabezado(tit, sub, der=""):
    st.markdown(f"""<div class="hdr"><div style="display:flex;align-items:center">
        <div class="ent">CONCEJO<br>DE BOGOTÁ D.C.</div><div><div class="tit">{tit}</div>
        <div class="sub">{sub}</div></div></div><div class="der">{der}</div></div>""", unsafe_allow_html=True)


def cargador(icono, tit, sub, clave, pista):
    st.markdown(f"""<div class="up-hdr"><div class="ic">{icono}</div><div>
        <div class="t">{tit}</div><div class="s">{sub}</div></div></div>""", unsafe_allow_html=True)
    arch = st.file_uploader(tit, type=["xlsx", "xlsm"], label_visibility="collapsed", key=clave)
    if arch is None:
        st.markdown(f"<div class='up-hint'>{pista}</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='up-ok'>✅ <span>Archivo cargado: <b>{fmt(arch.size / 1024)} KB</b>"
                    f"</span></div>", unsafe_allow_html=True)
    return arch


def pie_lateral():
    st.markdown("""<div class="side-foot"><b>Concejo de Bogotá</b><br>
        <span style="color:#5B6B82">"Tecnología al servicio de la democracia"</span></div>""",
                unsafe_allow_html=True)


with st.sidebar:
    vista = st.radio("Vista", ["📄 Papel", "🖨️ Tóner"], horizontal=True, key="vista",
                     label_visibility="collapsed")
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
    archivo = cargador("📂", "Archivo de papel", "Excel de entregas de papel", "up_papel",
                       "Usa el archivo <code>ENTREGA_PAPEL_*.xlsx</code>")
    st.markdown("<div class='up-sep'></div>", unsafe_allow_html=True)
    archivo_toner = cargador("🖨️", "Archivo de tóner", "Contadores y consumibles de impresoras",
                             "up_toner", "Usa el archivo <code>contadores_*.xlsx</code>")


# ----------------------------------------------------------------------------
# Pantalla de tóner e impresoras
# ----------------------------------------------------------------------------
def color_nivel(v, rojo=10, amarillo=25):
    if pd.isna(v):
        return "#9AA5B4"
    return ROJO if v <= rojo else "#F2B705" if v <= amarillo else AZUL_CLARO if v <= 50 else VERDE


def barra_nivel(v, rojo=10, amarillo=25):
    if pd.isna(v):
        return "<span style='color:#9AA5B4'>—</span>"
    return (f"<div class='nivel'><div class='bar'><span style='width:{max(min(v, 100), 2):.0f}%;"
            f"background:{color_nivel(v, rojo, amarillo)}'></span></div><b>{fmt(v)}%</b></div>")


def fig_niveles(d: pd.DataFrame, col: str, rojo=10, amarillo=25, umbrales=True):
    """Barras horizontales del nivel (%) por impresora, de menor a mayor."""
    d = d.dropna(subset=[col]).sort_values([col, "paginas"], ascending=[False, True])
    fig = go.Figure(go.Bar(
        y=d["nombre"], x=d[col], orientation="h",
        marker_color=[color_nivel(v, rojo, amarillo) for v in d[col]],
        text=d[col].map(lambda v: f"{fmt(v)}%"), textposition="outside", cliponaxis=False,
        customdata=d[["ip", "paginas"]].fillna(0).values,
        hovertemplate="%{y}<br>IP %{customdata[0]}<br>Nivel: %{x:.0f}%<br>"
                      "Páginas en el periodo: %{customdata[1]:,.0f}<extra></extra>"))
    if umbrales:
        for x, c in [(rojo, ROJO), (amarillo, "#F2B705")]:
            fig.add_vline(x=x, line_dash="dot", line_color=c, opacity=.8)
    fig.update_layout(showlegend=False, bargap=0.3,
                      xaxis=dict(range=[0, 112], ticksuffix="%", gridcolor="#EEF1F5"),
                      yaxis=dict(ticksuffix="  ", automargin=True, tickfont=dict(size=11)))
    return fig


def pantalla_toner(archivo_t):
    sub_base = "Mesa de Ayuda &nbsp;|&nbsp; Contadores y consumibles de impresoras"
    if archivo_t is None:
        encabezado("Gestión de Tóner e Impresoras", sub_base)
        st.info("⬅️ Carga el **archivo de tóner** (por ejemplo *contadores_iniciales_OCT-NOV_2026.xlsx*) "
                "desde la barra lateral para ver el tablero.")
        return
    try:
        imp_all, lect, cortes = cargar_toner(archivo_t.getvalue())
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo leer el archivo de tóner: {e}")
        return

    # ---- Filtros ----
    with st.sidebar:
        st.markdown("### ☰ Filtros")
        edif = st.multiselect("Edificio / sede", sorted(imp_all["edificio"].unique()), placeholder="Todos")
        tipos = st.multiselect("Tipo de impresora", ["Monocromática", "Color"], placeholder="Todas")
        estados = st.multiselect("Estado del tóner", tn.ORDEN_ESTADO, placeholder="Todos")
        buscar = st.text_input("🔎 Buscar ubicación, IP o serie")
        pie_lateral()

    imp = imp_all.copy()
    if edif:
        imp = imp[imp["edificio"].isin(edif)]
    if tipos:
        imp = imp[imp["tipo"].isin(tipos)]
    if estados:
        imp = imp[imp["estado"].isin(estados)]
    if buscar:
        m = (imp["ubicacion"].str.contains(buscar, case=False, regex=False) |
             imp["ip"].str.contains(buscar, case=False, regex=False) |
             imp["serie"].str.contains(buscar, case=False, regex=False))
        imp = imp[m]

    validos = [c for c in cortes if pd.notna(c)]
    dias = int(imp_all["dias_periodo"].iloc[0])
    if len(validos) >= 2:
        periodo = f"{validos[-2]:%d/%m/%Y} → {validos[-1]:%d/%m/%Y}"
        der = f"Periodo de lectura<br>📅 <b>{periodo}</b> ({dias} días)"
    else:
        periodo = f"{validos[-1]:%d/%m/%Y}" if validos else "—"
        der = f"Lectura<br>📅 <b>{periodo}</b>"
    encabezado("Gestión de Tóner e Impresoras", f"{sub_base} &nbsp;|&nbsp; Archivo: {archivo_t.name}", der)

    if imp.empty:
        st.warning("No hay impresoras con los filtros seleccionados.")
        return

    con_lect = imp[~imp["sin_lectura"]]
    pag = con_lect["paginas"].sum()
    dup = con_lect["paginas_duplex"].sum()
    n_crit = (imp["estado"] == "CRÍTICO").sum()
    n_bajo = (imp["estado"] == "BAJO").sum()
    n_kit = (imp["kit_mant"] <= 30).sum()
    reemplazo = (imp[imp["estado"].isin(["CRÍTICO", "BAJO"])]
                 .sort_values(["toner_min", "paginas"], ascending=[True, False]))

    tabs = st.tabs(["1. Resumen", "2. Nivel de tóner", "3. Impresión", "4. Kits", "5. Detalle por impresora"])

    # ======================= 1. RESUMEN =======================
    with tabs[0]:
        titulo(f"Indicadores principales ({periodo})")
        c = st.columns(4, gap="small")
        kpi(c[0], "🖨️", "Impresoras", fmt(len(imp)),
            f"{fmt(len(con_lect))} con lectura · {fmt((imp['tipo'] == 'Color').sum())} a color")
        kpi(c[1], "📑", "Páginas impresas", fmt(pag),
            f"en {dias} días · {fmt(pag / dias)} por día" if pag else "Se necesitan 2 lecturas")
        kpi(c[2], "🔁", "Impresión dúplex", f"{fmt(dup / pag * 100) if pag else '—'}%",
            f"{fmt(dup)} páginas a doble cara")
        kpi(c[3], "🔴", "Tóner por cambiar", fmt(n_crit + n_bajo),
            f"<span class='down'>{fmt(n_crit)} crítico</span> (≤{tn.UMBRAL_CRITICO}%) · "
            f"{fmt(n_bajo)} bajo (≤{tn.UMBRAL_BAJO}%)")
        st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
        c = st.columns(4, gap="small")
        kpi(c[0], "🔄", "Cambios de tóner", fmt(imp["cambio_toner"].sum()), "detectados en el periodo")
        kpi(c[1], "🛠️", "Kit mantenimiento ≤ 30%", fmt(n_kit), "impresoras para revisar")
        kpi(c[2], "📊", "Promedio por impresora", fmt(con_lect["paginas"].mean()),
            "páginas en el periodo")
        c[3].markdown("<div class='quote'>❝ Cada página cuenta ❞</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns([1, 1, 1.3], gap="medium")
        with c1, st.container(border=True):
            titulo("Estado del tóner", "Impresoras por nivel (color más bajo en las de color)")
            est = tn.conteo_estados(imp)
            est = est[est["impresoras"] > 0]
            a, b = st.columns([1.2, 1])
            with a:
                f = go.Figure(go.Pie(labels=est["estado"], values=est["impresoras"], hole=0.64, sort=False,
                                     marker=dict(colors=est["color"], line=dict(color="#fff", width=2)),
                                     textinfo="none", hovertemplate="%{label}: %{value} impresoras<extra></extra>"))
                f.add_annotation(text=f"<span style='font-size:24px'><b>{len(imp)}</b></span><br>impresoras",
                                 showarrow=False, font=dict(size=12))
                f.update_layout(showlegend=False)
                mostrar_fig(f, 250, leyenda=False)
            html = "<div style='padding-top:26px'>"
            for r in est.to_dict("records"):
                html += (f"<div style='display:flex;gap:8px;margin:0 0 12px 0;align-items:center'>"
                         f"<div style='min-width:13px;height:13px;background:{r['color']};border-radius:3px'></div>"
                         f"<div style='font-size:13px'>{r['estado'].capitalize()} <b>{r['impresoras']}</b></div></div>")
            b.markdown(html + "</div>", unsafe_allow_html=True)
        with c2, st.container(border=True):
            titulo("Páginas por edificio", "Simples y a doble cara")
            e = tn.por_edificio(con_lect).iloc[::-1]
            f = go.Figure()
            f.add_bar(y=e["edificio"], x=e["paginas"] - e["duplex"], name="Simple", orientation="h",
                      marker_color=AZUL, hovertemplate="%{y}<br>Simple: %{x:,.0f}<extra></extra>")
            f.add_bar(y=e["edificio"], x=e["duplex"], name="Dúplex", orientation="h", marker_color=AZUL_CLARO,
                      hovertemplate="%{y}<br>Dúplex: %{x:,.0f}<extra></extra>")
            f.add_scatter(y=e["edificio"], x=e["paginas"], mode="text", showlegend=False, cliponaxis=False,
                          text=e["paginas"].map(lambda v: f"  <b>{fmt(v)}</b>"), textposition="middle right",
                          hoverinfo="skip")
            f.update_layout(barmode="stack", bargap=0.4,
                            xaxis=dict(visible=False, range=[0, max(e["paginas"].max() * 1.3, 1)]),
                            yaxis=dict(ticksuffix="  ", automargin=True))
            mostrar_fig(f, 270)
        with c3, st.container(border=True):
            titulo("Top 10 impresoras con más páginas", "En el periodo de lectura")
            t10 = con_lect.nlargest(10, "paginas").iloc[::-1]
            f = go.Figure(go.Bar(y=t10["nombre"], x=t10["paginas"], orientation="h", marker_color=AZUL,
                                 text=t10["paginas"].map(lambda v: f"<b>{fmt(v)}</b>"), textposition="outside",
                                 cliponaxis=False,
                                 hovertemplate="%{y}<br>%{x:,.0f} páginas<extra></extra>"))
            f.update_layout(bargap=0.3, xaxis=dict(visible=False, range=[0, max(t10["paginas"].max() * 1.2, 1)]),
                            yaxis=dict(ticksuffix="  ", automargin=True, tickfont=dict(size=11)))
            mostrar_fig(f, 270, leyenda=False)

        c1, c2 = st.columns([1.5, 1], gap="medium")
        with c1, st.container(border=True):
            titulo("Prioridad de reemplazo de tóner",
                   f"Impresoras en estado crítico o bajo ({len(reemplazo)}), las que más imprimen primero")
            if reemplazo.empty:
                st.success("Ninguna impresora tiene el tóner en nivel crítico o bajo. 🎉")
            else:
                html = ("<table class='tn'><tr><th>Impresora</th><th>Edificio</th><th style='width:28%'>Tóner</th>"
                        "<th style='text-align:right'>Páginas/día</th></tr>")
                for r in reemplazo.head(12).to_dict("records"):
                    html += (f"<tr><td>{r['nombre']}<br><span class='ip'>{r['ip']} · {r['equipo']}</span></td>"
                             f"<td>{r['edificio']}</td><td>{barra_nivel(r['toner_min'])}</td>"
                             f"<td class='num'>{fmt(r['paginas_dia'], 1) if pd.notna(r['paginas_dia']) else '—'}"
                             f"</td></tr>")
                html += "</table>"
                if len(reemplazo) > 12:
                    html += f"<div class='nota'>…y {len(reemplazo) - 12} más. Ver pestaña «2. Nivel de tóner».</div>"
                st.markdown(html, unsafe_allow_html=True)
        with c2, st.container(border=True):
            titulo("Alertas y recomendaciones")
            html = ""
            if n_crit:
                nombres = ", ".join(imp.loc[imp["estado"] == "CRÍTICO", "nombre"].head(4))
                html += (f"<div class='alerta a-rojo'><div class='ic'>⚠️</div><div><b>{n_crit} con tóner crítico</b>"
                         f"<br>{nombres}. Programar el cambio de inmediato.</div></div>")
            if n_bajo:
                html += (f"<div class='alerta a-amar'><div class='ic'>⚠️</div><div><b>{n_bajo} con tóner bajo</b>"
                         f"<br>Tener cartuchos de reemplazo disponibles para las próximas semanas.</div></div>")
            if n_kit:
                nombres = ", ".join(imp.loc[imp["kit_mant"] <= 30, "nombre"].head(3))
                html += (f"<div class='alerta a-amar'><div class='ic'>🛠️</div><div><b>Kit de mantenimiento ≤ 30%"
                         f"</b><br>{nombres}.</div></div>")
            sin = imp[imp["sin_lectura"]]
            if not sin.empty:
                html += (f"<div class='alerta a-azul'><div class='ic'>ℹ️</div><div><b>{len(sin)} sin lectura</b><br>"
                         f"{', '.join(sin['nombre'].head(4))}. Verificar conexión o registrar contadores.</div></div>")
            notas = imp[imp["nota"].fillna("") != ""]
            for r in notas.head(3).to_dict("records"):
                html += (f"<div class='alerta a-azul'><div class='ic'>📝</div><div><b>Nota en el archivo</b><br>"
                         f"{r['nombre']}: {r['nota']}</div></div>")
            if pag and not con_lect.empty:
                top = con_lect.loc[con_lect["paginas"].idxmax()]
                html += (f"<div class='alerta a-azul'><div class='ic'>📊</div><div><b>Mayor uso</b><br>"
                         f"{top['nombre']}: {fmt(top['paginas'])} páginas ({fmt(top['paginas_dia'])} por día)."
                         f"</div></div>")
            if not html:
                html = "<div class='alerta a-verde'><div class='ic'>✅</div><div>Todo en orden.</div></div>"
            st.markdown(html, unsafe_allow_html=True)

    # ======================= 2. NIVEL DE TÓNER =======================
    with tabs[1]:
        c1, c2 = st.columns([1.4, 1], gap="medium")
        with c1, st.container(border=True):
            titulo("Nivel de tóner por impresora", "De menor a mayor · líneas: crítico 10% y bajo 25% · "
                   "en las de color se muestra el cartucho más bajo")
            d = imp.dropna(subset=["toner_min"])
            mostrar_fig(fig_niveles(d, "toner_min"), 22 * len(d) + 80, leyenda=False)
        with c2:
            color = imp[imp["tipo"] == "Color"]
            if not color.empty:
                with st.container(border=True):
                    titulo("Impresoras a color", "Nivel por cartucho (C, M, Y, N)")
                    f = go.Figure()
                    for col, nom, cc in [("cian", "Cian", "#00A3D9"), ("magenta", "Magenta", "#D6338A"),
                                         ("amarillo", "Amarillo", "#F2C200"), ("negro", "Negro", "#2B2B2B")]:
                        f.add_bar(x=color["nombre"], y=color[col], name=nom, marker_color=cc,
                                  text=color[col].map(lambda v: f"{fmt(v)}%" if pd.notna(v) else ""),
                                  textposition="outside", cliponaxis=False,
                                  hovertemplate="%{x}<br>" + nom + ": %{y:.0f}%<extra></extra>")
                    f.add_hline(y=tn.UMBRAL_BAJO, line_dash="dot", line_color="#F2B705")
                    f.update_layout(barmode="group", bargap=0.25,
                                    yaxis=dict(range=[0, 115], ticksuffix="%", gridcolor="#EEF1F5"))
                    mostrar_fig(f, 300)
            with st.container(border=True):
                cambios = imp[imp["cambio_toner"]]
                titulo("Cambios de tóner detectados", f"{len(cambios)} en el periodo (el nivel subió ≥ "
                       f"{tn.SUBIDA_CAMBIO} puntos o hay fecha de cambio)")
                if cambios.empty:
                    st.caption("No se detectaron cambios de tóner.")
                else:
                    html = "<table class='tn'><tr><th>Impresora</th><th class='num'>Antes</th><th class='num'>Ahora</th></tr>"
                    for r in cambios.to_dict("records"):
                        html += (f"<tr><td>{r['nombre']}<br><span class='ip'>{r['ip']}</span></td>"
                                 f"<td class='num'>{fmt(r['negro_ant'])}%</td>"
                                 f"<td class='num' style='color:{VERDE};font-weight:700'>{fmt(r['negro'])}%</td></tr>")
                    st.markdown(html + "</table>", unsafe_allow_html=True)
            with st.container(border=True):
                titulo("Nivel promedio por edificio")
                e = tn.por_edificio(imp)
                html = "<table class='tn'><tr><th>Edificio</th><th style='width:45%'>Tóner promedio</th>" \
                       "<th class='num'>Por cambiar</th></tr>"
                for r in e.to_dict("records"):
                    html += (f"<tr><td>{r['edificio']}</td><td>{barra_nivel(r['toner_prom'])}</td>"
                             f"<td class='num'>{fmt(r['criticas'])} de {fmt(r['impresoras'])}</td></tr>")
                st.markdown(html + "</table>", unsafe_allow_html=True)

    # ======================= 3. IMPRESIÓN =======================
    with tabs[2]:
        if not pag:
            st.info("Se necesitan al menos dos lecturas de contadores para calcular las páginas impresas.")
        else:
            rk = con_lect.sort_values("paginas", ascending=False)
            c1, c2 = st.columns([1.3, 1], gap="medium")
            with c1, st.container(border=True):
                n = st.slider("Mostrar top", 5, len(rk), min(20, len(rk)), key="top_toner") if len(rk) > 5 else len(rk)
                titulo(f"Top {n} impresoras por páginas impresas", "Simples y a doble cara")
                d = rk.head(n).iloc[::-1]
                f = go.Figure()
                f.add_bar(y=d["nombre"], x=d["paginas"] - d["paginas_duplex"], name="Simple", orientation="h",
                          marker_color=AZUL, hovertemplate="%{y}<br>Simple: %{x:,.0f}<extra></extra>")
                f.add_bar(y=d["nombre"], x=d["paginas_duplex"], name="Dúplex", orientation="h",
                          marker_color=AZUL_CLARO, hovertemplate="%{y}<br>Dúplex: %{x:,.0f}<extra></extra>")
                f.add_scatter(y=d["nombre"], x=d["paginas"], mode="text", showlegend=False, cliponaxis=False,
                              text=d["paginas"].map(lambda v: f"  <b>{fmt(v)}</b>"), textposition="middle right",
                              hoverinfo="skip")
                f.update_layout(barmode="stack", bargap=0.3,
                                xaxis=dict(visible=False, range=[0, d["paginas"].max() * 1.15]),
                                yaxis=dict(ticksuffix="  ", automargin=True, tickfont=dict(size=11)))
                mostrar_fig(f, 26 * n + 90)
            with c2:
                with st.container(border=True):
                    titulo("Páginas por piso y edificio")
                    pp = (con_lect.assign(piso=con_lect["piso"].map(lambda p: f"Piso {p:.0f}" if pd.notna(p) else "Sin piso"))
                          .groupby(["piso", "edificio"])["paginas"].sum().reset_index())
                    f = go.Figure()
                    for ed, cc in zip(sorted(pp["edificio"].unique()), [AZUL, AZUL_CLARO, VERDE, "#F2B705"]):
                        x = pp[pp["edificio"] == ed]
                        f.add_bar(x=x["piso"], y=x["paginas"], name=ed, marker_color=cc,
                                  hovertemplate="%{x}<br>" + ed + ": %{y:,.0f} páginas<extra></extra>")
                    f.update_layout(barmode="stack", yaxis=dict(gridcolor="#EEF1F5"),
                                    xaxis=dict(categoryorder="category ascending"))
                    mostrar_fig(f, 300)
                with st.container(border=True):
                    titulo("Uso de dúplex por edificio", "% de páginas impresas a doble cara")
                    e = tn.por_edificio(con_lect)
                    html = "<table class='tn'><tr><th>Edificio</th><th class='num'>Páginas</th><th style='width:42%'>Dúplex</th></tr>"
                    for r in e.to_dict("records"):
                        html += (f"<tr><td>{r['edificio']}</td><td class='num'>{fmt(r['paginas'])}</td>"
                                 f"<td>{barra_nivel(r['pct_duplex'], rojo=-1, amarillo=-1)}</td></tr>")
                    st.markdown(html + "</table>", unsafe_allow_html=True)
                    st.caption("Imprimir a doble cara ahorra papel: impulsar el dúplex en las impresoras de mayor uso.")

    # ======================= 4. KITS =======================
    with tabs[3]:
        c1, c2 = st.columns(2, gap="medium")
        with c1, st.container(border=True):
            titulo("Kit de mantenimiento", "Vida útil restante · líneas: 30% y 50%")
            d = imp.dropna(subset=["kit_mant"])
            mostrar_fig(fig_niveles(d, "kit_mant", rojo=30, amarillo=50), 22 * len(d) + 80, leyenda=False)
        with c2, st.container(border=True):
            titulo("Kit alimentador de documentos", "Vida útil restante · líneas: 30% y 50%")
            d = imp.dropna(subset=["kit_alim"])
            mostrar_fig(fig_niveles(d, "kit_alim", rojo=30, amarillo=50), 22 * len(d) + 80, leyenda=False)
        extra = imp[imp["kits_detalle"].fillna("") != ""]
        if not extra.empty:
            with st.container(border=True):
                titulo("Kits de impresoras a color (fusor / transferencia)")
                mostrar_tabla(extra[["nombre", "ip", "equipo", "kits_detalle"]].rename(columns={
                    "nombre": "Impresora", "ip": "IP", "equipo": "Equipo", "kits_detalle": "Kits"}))

    # ======================= 5. DETALLE =======================
    with tabs[4]:
        det = imp[["nombre", "edificio", "ip", "equipo", "serie", "tipo", "contador", "paginas", "pct_duplex",
                   "toner_min", "estado", "dias_restantes", "kit_mant", "kit_alim", "nota"]].copy()
        det = det.sort_values(["toner_min", "paginas"], ascending=[True, False])
        det = det.rename(columns={
            "nombre": "Impresora", "edificio": "Edificio", "ip": "IP", "equipo": "Equipo", "serie": "Serie",
            "tipo": "Tipo", "contador": "Contador actual", "paginas": "Páginas periodo", "pct_duplex": "% Dúplex",
            "toner_min": "Tóner", "estado": "Estado", "dias_restantes": "Días estimados de tóner",
            "kit_mant": "Kit mant.", "kit_alim": "Kit alim.", "nota": "Nota"})
        st.caption(f"{len(det)} impresoras · «Días estimados de tóner» es aproximado: solo se calcula si el nivel "
                   "bajó entre lecturas.")
        pc = st.column_config.ProgressColumn
        mostrar_tabla(det, height=560, column_config={
            "Tóner": pc(format="%d%%", min_value=0, max_value=100),
            "Kit mant.": pc(format="%d%%", min_value=0, max_value=100),
            "Kit alim.": pc(format="%d%%", min_value=0, max_value=100),
            "% Dúplex": st.column_config.NumberColumn(format="%.0f%%"),
            "Contador actual": st.column_config.NumberColumn(format="%d"),
            "Páginas periodo": st.column_config.NumberColumn(format="%d"),
            "Días estimados de tóner": st.column_config.NumberColumn(format="%d")})
        st.download_button("⬇️ Descargar CSV", det.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"impresoras_toner_{datetime.now():%Y%m%d}.csv", mime="text/csv")


if vista == "🖨️ Tóner":
    pantalla_toner(archivo_toner)
    st.stop()

# ----------------------------------------------------------------------------
# Pantalla de papel
# ----------------------------------------------------------------------------
if archivo is None:
    encabezado("Gestión de Consumo de Papel", "Mesa de Ayuda &nbsp;|&nbsp; Categoría: Suministrar papel")
    st.info("⬅️ Carga el archivo **ENTREGA_PAPEL_*.xlsx** desde la barra lateral para ver el tablero.")
    st.stop()

try:
    df_total, ing_carta_xls, ing_oficio_xls = cargar(archivo.getvalue())
except Exception as e:  # noqa: BLE001
    st.error(f"No se pudo leer el archivo: {e}")
    st.stop()

if df_total.empty:
    st.warning("El archivo no tiene registros de entregas.")
    st.stop()

# ----------------------------------------------------------------------------
# Filtros (barra lateral)
# ----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ☰ Filtros")
    fmin, fmax = df_total["fecha"].min().date(), df_total["fecha"].max().date()
    rango = st.date_input("Periodo", value=(fmin, fmax), min_value=fmin, max_value=fmax,
                          format="DD/MM/YYYY")
    meses_disp = [m for m in proc.MESES_ES.values() if m in set(df_total["mes"])]
    meses = st.multiselect("Mes", meses_disp, placeholder="Todos")
    sedes = st.multiselect("Sede", sorted(df_total["sede"].unique()), placeholder="Todas")
    deps = st.multiselect("Dependencia del usuario", sorted(df_total["dependencia"].dropna().unique()),
                          placeholder="Todas")
    uans = st.multiselect("UAN", sorted(df_total["uan"].dropna().unique(),
                                        key=lambda s: int(s.split()[-1])), placeholder="Todas")
    insumo = st.selectbox("Tipo de insumo", ["Todos", "Papel carta", "Papel oficio"])

    with st.expander("⚙️ Inventario ingresado"):
        st.caption("Tomado de las celdas B2 y C2 de la hoja ENTREGA. Puedes ajustarlo.")
        ing_carta = st.number_input("Resmas carta ingresadas", value=float(np.nan_to_num(ing_carta_xls)),
                                    step=10.0)
        ing_oficio = st.number_input("Resmas oficio ingresadas", value=float(np.nan_to_num(ing_oficio_xls)),
                                     step=10.0)
        ventana = st.slider("Días para calcular el consumo promedio", 30, 180, 90, 15)

    pie_lateral()

df = df_total.copy()
if isinstance(rango, (list, tuple)) and len(rango) == 2:
    df = df[(df["fecha"].dt.date >= rango[0]) & (df["fecha"].dt.date <= rango[1])]
if meses:
    df = df[df["mes"].isin(meses)]
if sedes:
    df = df[df["sede"].isin(sedes)]
if deps or uans:
    df = df[df["dependencia"].isin(deps) | df["uan"].isin(uans)]
if insumo == "Papel carta":
    df = df[df["carta"] > 0].assign(oficio=0)
elif insumo == "Papel oficio":
    df = df[df["oficio"] > 0].assign(carta=0)
df = df.assign(total=df["carta"] + df["oficio"])

# Texto del periodo
if df.empty:
    periodo_txt = "Sin datos"
else:
    a, b = df["fecha"].min(), df["fecha"].max()
    periodo_txt = (f"{proc.MESES_ES[a.month]} - {proc.MESES_ES[b.month]} {b.year}"
                   if a.year == b.year else
                   f"{proc.MESES_ES[a.month]} {a.year} - {proc.MESES_ES[b.month]} {b.year}")

# ----------------------------------------------------------------------------
# Encabezado
# ----------------------------------------------------------------------------
ult = df_total["fecha"].max()
st.markdown(f"""
<div class="hdr">
  <div style="display:flex;align-items:center">
    <div class="ent">CONCEJO<br>DE BOGOTÁ D.C.</div>
    <div><div class="tit">Gestión de Consumo de Papel</div>
      <div class="sub">Mesa de Ayuda &nbsp;|&nbsp; Categoría: Suministrar papel &nbsp;|&nbsp;
        Archivo: {archivo.name}</div></div>
  </div>
  <div class="der">Datos de entregas registradas<br>📅 Último registro: <b>{ult:%d/%m/%Y}</b></div>
</div>""", unsafe_allow_html=True)

if df.empty:
    st.warning("No hay registros con los filtros seleccionados.")
    st.stop()

# Cálculos comunes
men = proc.resumen_mensual(df)
inv = proc.estado_inventario(df_total, ing_carta, ing_oficio, ventana)
inv_total = dict(insumo="Total papel", actual=inv["actual"].sum(), prom_mensual=inv["prom_mensual"].sum(),
                 prox_3_meses=inv["prox_3_meses"].sum(), proyectado=inv["proyectado"].sum())
dt = df_total["fecha"].max() - pd.Timedelta(days=ventana)
diario_tot = df_total.loc[df_total["fecha"] > dt, "total"].sum() / ventana
inv_total["cobertura_dias"] = inv_total["actual"] / diario_tot if diario_tot > 0 else np.inf

tabs = st.tabs(["1. Resumen", "2. Consumo", "3. Por Sede", "4. Por Dependencia", "5. Por UAN",
                "6. Inventario", "7. Proyección", "8. Detalle de casos"])

# ============================================================================
# 1. RESUMEN
# ============================================================================
with tabs[0]:
    titulo(f"Indicadores principales ({periodo_txt})")

    # Comparativo último mes vs anterior
    def var_mes(col):
        if len(men) < 2:
            return None
        return proc.variacion(men[col].iloc[-1], men[col].iloc[-2])

    n_dep_tot = df_total["dependencia"].nunique()
    n_uan_tot = df_total["uan"].nunique()

    # --- Fila 1: indicadores (2 filas de 4 para que respiren) ---
    c = st.columns(4, gap="small")
    kpi(c[0], "📋", "Casos atendidos", fmt(df["caso"].nunique()), fmt_var(var_mes("casos")))
    kpi(c[1], "📄", "Resmas carta", fmt_r(df["carta"].sum()),
        fmt_var(var_mes("carta"), invertir=True))
    kpi(c[2], "📃", "Resmas oficio", fmt_r(df["oficio"].sum()),
        fmt_var(var_mes("oficio"), invertir=True))
    kpi(c[3], "🗂️", "Total resmas", fmt_r(df["total"].sum()),
        f"entregadas · {fmt(df['total'].sum() * proc.HOJAS_POR_RESMA)} hojas")
    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
    c = st.columns(4, gap="small")
    kpi(c[0], "📈", "Promedio mensual", fmt(men["total"].mean(), 1),
        f"resmas · {fmt(len(men))} meses con datos")
    kpi(c[1], "🏢", "Dependencias", fmt(df["dependencia"].nunique()), f"atendidas de {n_dep_tot}")
    kpi(c[2], "👥", "UAN", fmt(df["uan"].nunique()), f"atendidas de {n_uan_tot}")
    c[3].markdown("<div class='quote'>❝ Datos que imprimen eficiencia ❞</div>", unsafe_allow_html=True)

    def grafico_gauge(dias, maximo, color):
        gfig = fig_gauge(dias, maximo, color)
        try:
            st.plotly_chart(gfig, config={"displayModeBar": False}, width="stretch", key=_clave())
        except TypeError:
            st.plotly_chart(gfig, config={"displayModeBar": False}, use_container_width=True, key=_clave())

    def tabla_proyeccion():
        filas = list(inv.to_dict("records")) + [inv_total]
        html = ("<table class='proy'><tr><th>Insumo</th><th>Prom.<br>mensual</th><th>Próx.<br>3 meses</th>"
                "<th>Inventario<br>actual</th><th>Inventario<br>proyectado</th></tr>")
        for r in filas:
            color = ROJO if r["proyectado"] < 0 else VERDE
            negrita = "font-weight:700;" if r["insumo"].startswith("Total") else ""
            html += (f"<tr style='{negrita}'><td>{r['insumo']}</td><td>{fmt(r['prom_mensual'])}</td>"
                     f"<td>{fmt(r['prox_3_meses'])}</td><td>{fmt_r(r['actual'])}</td>"
                     f"<td style='color:{color};font-weight:700'>{fmt(r['proyectado'])}</td></tr>")
        return html + "</table>"

    # --- Fila 2: tendencia + distribución ---
    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    c1, c2 = st.columns([1.9, 1], gap="medium")
    with c1, st.container(border=True):
        titulo("Tendencia mensual de consumo", "Resmas entregadas (barras) y casos atendidos (línea)")
        mostrar_fig(fig_tendencia(men), 380)
    with c2, st.container(border=True):
        titulo("Distribución por tipo de insumo", periodo_txt)
        a, b = st.columns([1.25, 1])
        with a:
            mostrar_fig(fig_donut(df["carta"].sum(), df["oficio"].sum()), 260, leyenda=False)
        b.markdown(leyenda_donut(df["carta"].sum(), df["oficio"].sum()), unsafe_allow_html=True)

    # --- Fila 3: rankings ---
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1, st.container(border=True):
        titulo("Top 5 dependencias", "Resmas entregadas")
        mostrar_fig(fig_barras_h(proc.top_n(df, "dependencia", 5), "dependencia"), 270)
    with c2, st.container(border=True):
        titulo("Top 5 UAN con mayor consumo", "Resmas entregadas")
        mostrar_fig(fig_barras_h(proc.top_n(df, "uan", 5), "uan"), 270)
    with c3, st.container(border=True):
        titulo("Consumo por sede", "Resmas entregadas")
        sede_df = proc.top_n(df, "sede", 0)
        sede_df["sede"] = sede_df["sede"].str.replace(r" \(.*\)", "", regex=True)
        mostrar_fig(fig_barras_h(sede_df, "sede"), 270)

    # --- Fila 4: inventario + alertas ---
    c1, c2 = st.columns([1.5, 1], gap="medium")
    with c1, st.container(border=True):
        titulo("Estado actual del inventario", "Días de cobertura al ritmo de consumo actual")
        items = [("Papel carta", inv.iloc[0]["actual"], inv.iloc[0]["cobertura_dias"]),
                 ("Papel oficio", inv.iloc[1]["actual"], inv.iloc[1]["cobertura_dias"]),
                 ("Total papel", inv_total["actual"], inv_total["cobertura_dias"])]
        max_gauge = max(365, *[d for *_, d in items if np.isfinite(d)])
        g = st.columns(3, gap="medium")
        for col, (nom, act, dias) in zip(g, items):
            estado, color = proc.clasificar_cobertura(dias)
            with col:
                st.markdown(f"<div style='text-align:center;min-height:62px'>"
                            f"<div style='font-weight:700;color:{AZUL_OSC};font-size:14px'>{nom}</div>"
                            f"<div style='font-size:22px;font-weight:700;white-space:nowrap'>{fmt_r(act)}"
                            f" <span style='font-size:12px;font-weight:400;color:{GRIS_TXT}'>resmas</span>"
                            f"</div></div>", unsafe_allow_html=True)
                grafico_gauge(dias, max_gauge, color)
                st.markdown(f"<div style='text-align:center;font-size:12px;color:{GRIS_TXT}'>días de cobertura"
                            f"</div><div style='text-align:center;margin:6px 0 4px'>"
                            f"<span class='badge' style='background:{color}'>{estado}</span></div>",
                            unsafe_allow_html=True)

    with c2, st.container(border=True):
        titulo("Alertas y recomendaciones")
        html = ""
        for r in inv.to_dict("records"):
            estado, _ = proc.clasificar_cobertura(r["cobertura_dias"])
            dias_txt = fmt(r["cobertura_dias"]) if np.isfinite(r["cobertura_dias"]) else "∞"
            if estado == "CRÍTICO":
                clase, ic, msg = "a-rojo", "⚠️", "Generar solicitud de compra de inmediato."
            elif estado == "ATENCIÓN":
                clase, ic, msg = "a-amar", "⚠️", "Planear la solicitud de compra en las próximas semanas."
            else:
                clase, ic, msg = "a-verde", "✅", "Inventario en nivel óptimo."
            html += (f"<div class='alerta {clase}'><div class='ic'>{ic}</div><div><b>{r['insumo']}</b> · "
                     f"{dias_txt} días de cobertura<br>Quedan {fmt_r(r['actual'])} resmas. {msg}</div></div>")
        top_dep = proc.top_n(df, "dependencia", 1)
        if not top_dep.empty:
            t = top_dep.iloc[0]
            html += (f"<div class='alerta a-azul'><div class='ic'>📊</div><div><b>Mayor consumo</b><br>"
                     f"{t['dependencia']}: {fmt_r(t['total'])} resmas en {fmt(t['casos'])} casos.</div></div>")
        menor = inv.loc[inv["cobertura_dias"].idxmin()]
        html += (f"<div class='alerta a-azul'><div class='ic'>ℹ️</div><div>Con el consumo de los últimos "
                 f"{ventana} días, el <b>{menor['insumo'].lower()}</b> alcanza para ~<b>"
                 f"{fmt(menor['cobertura_dias'] / 30, 1)} meses</b>. Iniciar compra cuando la cobertura "
                 f"sea ≤ 60 días.</div></div>")
        st.markdown(html, unsafe_allow_html=True)

    # --- Fila 5: proyección + evolución ---
    c1, c2 = st.columns([1, 1.2], gap="medium")
    with c1, st.container(border=True):
        titulo("Proyección de consumo", "Próximos 3 meses")
        st.markdown(tabla_proyeccion(), unsafe_allow_html=True)
    with c2, st.container(border=True):
        titulo("Evolución del inventario disponible", "Resmas en bodega después de cada entrega")
        mostrar_fig(fig_evolucion(proc.evolucion_inventario(df_total, ing_carta, ing_oficio)), 260)

# ============================================================================
# 2. CONSUMO
# ============================================================================
with tabs[1]:
    with st.container(border=True):
        titulo("Consumo mensual", periodo_txt)
        mostrar_fig(fig_tendencia(men), 400)
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        titulo("Resmas entregadas por semana")
        sem = df.set_index("fecha")[["carta", "oficio"]].resample("W-MON").sum().reset_index()
        f = go.Figure()
        f.add_scatter(x=sem["fecha"], y=sem["carta"], name="Papel carta", line=dict(color=AZUL, width=2))
        f.add_scatter(x=sem["fecha"], y=sem["oficio"], name="Papel oficio", line=dict(color=AZUL_CLARO, width=2))
        f.update_layout(yaxis=dict(gridcolor="#EEF1F5"))
        mostrar_fig(f, 300)
    with c2, st.container(border=True):
        titulo("Casos por día de la semana")
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        dsem = df.groupby(df["fecha"].dt.dayofweek)["caso"].nunique().reindex(range(7), fill_value=0)
        f = go.Figure(go.Bar(x=dias, y=dsem.values, marker_color=AZUL, text=dsem.values, textposition="outside"))
        f.update_layout(yaxis=dict(gridcolor="#EEF1F5"))
        mostrar_fig(f, 300)
    with st.container(border=True):
        titulo("Tabla mensual")
        t = men[["mes", "casos", "carta", "oficio", "total"]].rename(columns={
            "mes": "Mes", "casos": "Casos", "carta": "Resmas carta", "oficio": "Resmas oficio", "total": "Total"})
        mostrar_tabla(t)

# ============================================================================
# 3. POR SEDE
# ============================================================================
with tabs[2]:
    sede_df = proc.top_n(df, "sede", 0)
    cols = st.columns(len(sede_df) or 1)
    for col, r in zip(cols, sede_df.to_dict("records")):
        with col, st.container(border=True):
            titulo(r["sede"])
            a, b, cc = st.columns(3)
            a.metric("Casos", fmt(r["casos"]))
            b.metric("Resmas carta", fmt(r["carta"], 1) if r["carta"] % 1 else fmt(r["carta"]))
            cc.metric("Resmas oficio", fmt(r["oficio"]))
    with st.container(border=True):
        titulo("Consumo mensual por sede (total resmas)")
        ms = df.groupby(["periodo", "sede"])["total"].sum().reset_index()
        ms["mes"] = ms["periodo"].dt.month.map(proc.MESES_ES)
        f = go.Figure()
        for sede, color in zip(sorted(ms["sede"].unique()), [AZUL_CLARO, AZUL, VERDE, "#F2B705"]):
            d = ms[ms["sede"] == sede]
            f.add_bar(x=d["mes"], y=d["total"], name=sede, marker_color=color, text=d["total"],
                      textposition="outside")
        f.update_layout(barmode="group", yaxis=dict(gridcolor="#EEF1F5"))
        mostrar_fig(f, 360)

# ============================================================================
# 4 y 5. POR DEPENDENCIA / POR UAN
# ============================================================================
for tab, col_g, nombre in [(tabs[3], "dependencia", "Dependencia"), (tabs[4], "uan", "UAN")]:
    with tab:
        rk = proc.top_n(df, col_g, 0)
        if rk.empty:
            st.info(f"No hay entregas a {nombre.lower()}s con los filtros actuales.")
            continue
        c1, c2 = st.columns([1.3, 1], gap="medium")
        with c1, st.container(border=True):
            n = (st.slider("Mostrar top", 5, len(rk), min(15, len(rk)), key=f"top_{col_g}")
                 if len(rk) > 5 else len(rk))
            titulo(f"Top {n} {nombre.lower()}s por resmas entregadas")
            mostrar_fig(fig_barras_h(rk.head(n), col_g), 34 * n + 90)
        with c2, st.container(border=True):
            titulo(f"Ranking completo ({len(rk)})")
            mostrar_tabla(rk.rename(columns={col_g: nombre, "carta": "Carta", "oficio": "Oficio",
                                             "total": "Total", "casos": "Casos"}),
                          height=min(35 * len(rk) + 40, 34 * n + 170),
                          column_config={nombre: st.column_config.TextColumn(width="medium"),
                                         "Carta": st.column_config.NumberColumn(width="small"),
                                         "Oficio": st.column_config.NumberColumn(width="small"),
                                         "Total": st.column_config.NumberColumn(width="small"),
                                         "Casos": st.column_config.NumberColumn(width="small")})

# ============================================================================
# 6. INVENTARIO
# ============================================================================
with tabs[5]:
    c = st.columns(4)
    for i, r in enumerate(inv.to_dict("records")):
        col = c[i]
        estado, color = proc.clasificar_cobertura(r["cobertura_dias"])
        kpi(col, "📦", f"{r['insumo']} disponible", fmt(r["actual"], 1) if r["actual"] % 1 else fmt(r["actual"]),
            f"Ingresadas {fmt(r['ingresado'])} · Gastadas {fmt(r['consumido'], 1) if r['consumido'] % 1 else fmt(r['consumido'])}")
        kpi(c[i + 2], "⏳", f"Cobertura {r['insumo'].lower()}",
            (fmt(r["cobertura_dias"]) + " días") if np.isfinite(r["cobertura_dias"]) else "∞",
            f"<span class='badge' style='background:{color}'>{estado}</span>")
    st.write("")
    with st.container(border=True):
        titulo("Resmas disponibles en el tiempo", "Inventario ingresado menos entregas acumuladas (todas las sedes)")
        mostrar_fig(fig_evolucion(proc.evolucion_inventario(df_total, ing_carta, ing_oficio)), 380)
    st.caption("Nota: el inventario se calcula sobre todas las entregas del archivo, sin aplicar los filtros.")

# ============================================================================
# 7. PROYECCIÓN
# ============================================================================
with tabs[6]:
    c1, c2 = st.columns([1, 1.3])
    with c1, st.container(border=True):
        titulo("Proyección de consumo (próximos 3 meses)", f"Promedio basado en los últimos {ventana} días")
        st.markdown(tabla_proyeccion(), unsafe_allow_html=True)
    with c2, st.container(border=True):
        titulo("Proyección del inventario (12 meses)")
        hoy = df_total["fecha"].max()
        meses_fut = pd.date_range(hoy, periods=13, freq="30D")
        f = go.Figure()
        for r, color in zip(inv.to_dict("records"), [AZUL, AZUL_CLARO]):
            y = [r["actual"] - r["prom_mensual"] * i for i in range(13)]
            f.add_scatter(x=meses_fut, y=y, name=r["insumo"], line=dict(color=color, width=2.5))
        f.add_hline(y=0, line_dash="dash", line_color=ROJO)
        f.update_layout(yaxis=dict(title="Resmas", gridcolor="#EEF1F5"))
        mostrar_fig(f, 320)

# ============================================================================
# 8. DETALLE
# ============================================================================
with tabs[7]:
    det = df[["fecha", "caso", "sede", "impresora", "tipo_usuario", "carta", "oficio", "total",
              "contador_c", "contador_o"]].sort_values("fecha", ascending=False)
    det = det.rename(columns={"fecha": "Fecha", "caso": "Caso", "sede": "Sede", "impresora": "Impresora / Ubicación",
                              "tipo_usuario": "Tipo", "carta": "Carta", "oficio": "Oficio", "total": "Total",
                              "contador_c": "Contador C", "contador_o": "Contador O"})
    buscar = st.text_input("🔎 Buscar caso o ubicación")
    if buscar:
        m = det["Caso"].astype(str).str.contains(buscar, case=False) | \
            det["Impresora / Ubicación"].str.contains(buscar, case=False)
        det = det[m]
    st.caption(f"{len(det)} registros")
    mostrar_tabla(det, height=520, column_config={"Fecha": st.column_config.DateColumn(format="DD/MM/YYYY")})
    st.download_button("⬇️ Descargar CSV", det.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"detalle_entregas_{datetime.now():%Y%m%d}.csv", mime="text/csv")
