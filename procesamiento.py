"""
Lectura y cálculos del archivo ENTREGA_PAPEL (Concejo de Bogotá).

Estructura esperada de la hoja ENTREGA:
  - B2 / C2 : resmas ingresadas (carta / oficio)
  - Una fila de encabezados con FECHA, CASO, CARTA, OFICIO, CONTADOR C,
    CONTADOR O, IMPRESORA, repetida una vez por sede (bloques lado a lado).
  - El nombre de la sede está en la celda justo encima de "FECHA"
    (ej. CONCEJO, CAD).
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

import numpy as np
import pandas as pd
import openpyxl

MESES_ES = {1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",
            7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre",
            11: "Noviembre", 12: "Diciembre"}
NOMBRE_SEDE = {"CONCEJO": "Sede Principal (Concejo)", "CAD": "Sede Administrativa (CAD)"}
PATRON_UAN = re.compile(r"^\s*OFICINA\s+(\d+)\s*$", re.IGNORECASE)
HOJAS_POR_RESMA = 500


@dataclass
class DatosPapel:
    entregas: pd.DataFrame          # una fila por caso/entrega
    ingreso_carta: float            # resmas ingresadas al inventario
    ingreso_oficio: float


# ----------------------------------------------------------------------------
# Lectura
# ----------------------------------------------------------------------------
def _valor_formula(valor_cache, formula):
    """Devuelve el valor calculado; si no hay caché, intenta resolver sumas simples (=400+800)."""
    if isinstance(valor_cache, (int, float)):
        return float(valor_cache)
    if isinstance(formula, str) and re.fullmatch(r"=\s*[\d.\s+]+", formula):
        return float(sum(float(x) for x in formula[1:].split("+") if x.strip()))
    if isinstance(formula, (int, float)):
        return float(formula)
    return np.nan


def leer_excel(contenido: bytes, hoja: str = "ENTREGA") -> DatosPapel:
    wb_val = openpyxl.load_workbook(io.BytesIO(contenido), data_only=True)
    wb_for = openpyxl.load_workbook(io.BytesIO(contenido), data_only=False)
    if hoja not in wb_val.sheetnames:
        hoja = wb_val.sheetnames[0]
    ws_v, ws_f = wb_val[hoja], wb_for[hoja]

    # Inventario ingresado (B2 = carta, C2 = oficio)
    ingreso_carta = _valor_formula(ws_v["B2"].value, ws_f["B2"].value)
    ingreso_oficio = _valor_formula(ws_v["C2"].value, ws_f["C2"].value)

    filas = [list(r) for r in ws_v.iter_rows(values_only=True)]

    # Buscar fila de encabezados
    fila_enc = None
    for i, fila in enumerate(filas):
        textos = [str(v).strip().upper() if v is not None else "" for v in fila]
        if "FECHA" in textos and "CASO" in textos:
            fila_enc = i
            break
    if fila_enc is None:
        raise ValueError("No se encontró la fila de encabezados (FECHA, CASO, ...).")

    enc = [str(v).strip().upper() if v is not None else "" for v in filas[fila_enc]]
    inicios = [j for j, t in enumerate(enc) if t == "FECHA"]

    bloques = []
    for k, ini in enumerate(inicios):
        fin = inicios[k + 1] if k + 1 < len(inicios) else len(enc)
        cols = {enc[j]: j for j in range(ini, fin) if enc[j]}
        sede = filas[fila_enc - 1][ini] if fila_enc > 0 else None
        sede = str(sede).strip().upper() if sede else f"SEDE {k + 1}"

        registros = []
        for fila in filas[fila_enc + 1:]:
            fecha = fila[cols["FECHA"]] if cols.get("FECHA") is not None else None
            caso = fila[cols["CASO"]] if cols.get("CASO") is not None else None
            if fecha is None and caso is None:
                continue
            registros.append({
                "fecha": fecha,
                "caso": caso,
                "carta": fila[cols["CARTA"]] if "CARTA" in cols else 0,
                "oficio": fila[cols["OFICIO"]] if "OFICIO" in cols else 0,
                "contador_c": fila[cols["CONTADOR C"]] if "CONTADOR C" in cols else None,
                "contador_o": fila[cols["CONTADOR O"]] if "CONTADOR O" in cols else None,
                "impresora": fila[cols["IMPRESORA"]] if "IMPRESORA" in cols else None,
                "sede_cod": sede,
            })
        bloques.append(pd.DataFrame(registros))

    df = pd.concat(bloques, ignore_index=True) if bloques else pd.DataFrame()
    return DatosPapel(_limpiar(df), ingreso_carta, ingreso_oficio)


def _limpiar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce", dayfirst=True)
    df = df.dropna(subset=["fecha"])
    for c in ["carta", "oficio", "contador_c", "contador_o"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df[["carta", "oficio"]] = df[["carta", "oficio"]].fillna(0)
    df["total"] = df["carta"] + df["oficio"]
    df["caso"] = df["caso"].astype("string").str.replace(r"\.0$", "", regex=True)

    imp = df["impresora"].fillna("SIN DATO").astype(str).str.strip().str.upper()
    imp = imp.str.replace(r"\s+", " ", regex=True)
    df["impresora"] = imp
    uan = imp.str.extract(PATRON_UAN)[0]
    df["tipo_usuario"] = np.where(uan.notna(), "UAN", "Dependencia")
    df["uan"] = np.where(uan.notna(), "UAN " + uan.fillna(""), None)
    df["dependencia"] = np.where(uan.isna(), imp.str.title(), None)

    df["sede"] = df["sede_cod"].map(NOMBRE_SEDE).fillna(df["sede_cod"].str.title())
    df["anio"] = df["fecha"].dt.year
    df["mes_num"] = df["fecha"].dt.month
    df["mes"] = df["mes_num"].map(MESES_ES)
    df["periodo"] = df["fecha"].dt.to_period("M")
    return df.sort_values("fecha").reset_index(drop=True)


# ----------------------------------------------------------------------------
# Cálculos
# ----------------------------------------------------------------------------
def variacion(actual: float, anterior: float) -> float | None:
    if anterior in (0, None) or pd.isna(anterior):
        return None
    return (actual - anterior) / anterior * 100


def resumen_mensual(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["periodo", "mes", "casos", "carta", "oficio", "total"])
    g = (df.groupby("periodo")
           .agg(casos=("caso", "nunique"), carta=("carta", "sum"),
                oficio=("oficio", "sum"), total=("total", "sum"))
           .reset_index())
    g["mes"] = g["periodo"].dt.month.map(MESES_ES)
    if g["periodo"].dt.year.nunique() > 1:
        g["mes"] = g["mes"] + " " + g["periodo"].dt.year.astype(str)
    return g


def top_n(df: pd.DataFrame, col: str, n: int = 5) -> pd.DataFrame:
    d = df[df[col].notna()]
    if d.empty:
        return pd.DataFrame(columns=[col, "carta", "oficio", "total", "casos"])
    g = (d.groupby(col).agg(carta=("carta", "sum"), oficio=("oficio", "sum"),
                            total=("total", "sum"), casos=("caso", "nunique"))
           .reset_index().sort_values(["total", "carta"], ascending=False))
    return g.head(n) if n else g


def estado_inventario(df_total: pd.DataFrame, ingreso_carta: float, ingreso_oficio: float,
                      dias_ventana: int = 90) -> pd.DataFrame:
    """Inventario actual, consumo diario (últimos `dias_ventana` días) y días de cobertura."""
    fecha_corte = df_total["fecha"].max()
    ventana = df_total[df_total["fecha"] > fecha_corte - pd.Timedelta(days=dias_ventana)]
    filas = []
    for insumo, col, ingreso in [("Papel carta", "carta", ingreso_carta),
                                 ("Papel oficio", "oficio", ingreso_oficio)]:
        consumido = df_total[col].sum()
        actual = ingreso - consumido
        diario = ventana[col].sum() / dias_ventana
        mensual = diario * 30
        cobertura = actual / diario if diario > 0 else np.inf
        filas.append(dict(insumo=insumo, ingresado=ingreso, consumido=consumido,
                          actual=actual, prom_mensual=mensual,
                          prox_3_meses=mensual * 3, proyectado=actual - mensual * 3,
                          cobertura_dias=cobertura))
    return pd.DataFrame(filas)


def clasificar_cobertura(dias: float) -> tuple[str, str]:
    """(estado, color) según días de cobertura."""
    if dias <= 60:
        return "CRÍTICO", "#D64545"
    if dias <= 120:
        return "ATENCIÓN", "#F2B705"
    return "ÓPTIMO", "#3BAA4A"


def evolucion_inventario(df_total: pd.DataFrame, ingreso_carta: float,
                         ingreso_oficio: float) -> pd.DataFrame:
    d = (df_total.groupby("fecha")[["carta", "oficio"]].sum().sort_index().cumsum())
    d["Papel carta"] = ingreso_carta - d["carta"]
    d["Papel oficio"] = ingreso_oficio - d["oficio"]
    return d[["Papel carta", "Papel oficio"]].reset_index()
