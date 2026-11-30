"""
Lectura y cálculos del archivo de contadores / tóner de impresoras (Concejo de Bogotá).

Estructura esperada (hoja única, ej. contadores_iniciales_OCT-NOV_2026.xlsx):
  - Fila de encabezados con: Ubicación, IP, Marca, Modelo, serie y luego un bloque
    de columnas por cada corte (lectura):
        DIFERENCIA CONTADORES (= contador total) | DUPLEX | TONER | FECHA CAMBIO TONER |
        KIT MANTENIMIENTO | FECHA CAMBIO KIT | KIT ALIMENTADOR DOCUMENTOS
  - La fecha del corte está encima del bloque (fila 1, celda combinada).
  - Una última columna "DIFERENCIA CONTADORES" sin fecha encima es la resta; se ignora
    y se recalcula.
  - Impresoras a color: el tóner viene como texto "N--> 50%" y las filas siguientes
    (sin IP) traen "C--> ...", "M--> ...", "Y--> ...". Los kits pueden venir como
    "KIT FUSOR 90%" / "KIT TRANSFER 90%".
Se admiten 2 o más cortes (columnas de bloques adicionales a la derecha).
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import openpyxl
import pandas as pd

CAMPOS_BLOQUE = {
    "DIFERENCIA CONTADORES": "contador", "CONTADOR": "contador", "CONTADORES": "contador",
    "DUPLEX": "duplex", "TONER": "toner", "FECHA CAMBIO TONER": "fecha_toner",
    "KIT MANTENIMIENTO": "kit_mant", "FECHA CAMBIO KIT": "fecha_kit",
    "KIT ALIMENTADOR DOCUMENTOS": "kit_alim",
}
CANALES = {"N": "negro", "K": "negro", "C": "cian", "M": "magenta", "Y": "amarillo", "A": "amarillo"}
PAT_CANAL = re.compile(r"^\s*([NKCMYA])\s*-*>\s*(\d+(?:[.,]\d+)?)\s*%?", re.IGNORECASE)
PAT_KIT = re.compile(r"(KIT\s+[A-ZÁÉÍÓÚ]+)\s*(\d+(?:[.,]\d+)?)\s*%?", re.IGNORECASE)
PAT_PCT = re.compile(r"(\d+(?:[.,]\d+)?)\s*%?")

# Umbrales de estado del tóner (%)
UMBRAL_CRITICO = 10
UMBRAL_BAJO = 25
UMBRAL_MEDIO = 50
# Subida mínima del nivel entre cortes para considerar que se cambió el tóner (puntos %)
SUBIDA_CAMBIO = 30


@dataclass
class DatosToner:
    impresoras: pd.DataFrame   # una fila por impresora con el último corte y la variación
    lecturas: pd.DataFrame     # una fila por impresora x corte
    cortes: list               # fechas de los cortes (Timestamp), en orden


# ----------------------------------------------------------------------------
# Utilidades de lectura
# ----------------------------------------------------------------------------
def _txt(v) -> str:
    return re.sub(r"\s+", " ", str(v).replace("\xa0", " ")).strip() if v is not None else ""


def _pct(v):
    """Nivel en % (0-100). Acepta 0.8, 80, '80%', 'N--> 80%'."""
    if v is None or v == "":
        return np.nan
    if isinstance(v, (int, float)):
        return float(v) * 100 if v <= 1 else float(v)
    m = PAT_PCT.search(str(v))
    if not m:
        return np.nan
    x = float(m.group(1).replace(",", "."))
    return x * 100 if x <= 1 and "%" not in str(v) else x


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(".", "").replace(",", "."))
    except (TypeError, ValueError):
        return np.nan


def _fecha(v):
    if isinstance(v, datetime):
        return pd.Timestamp(v)
    if v in (None, ""):
        return pd.NaT
    return pd.to_datetime(v, errors="coerce", dayfirst=True)


def _edificio(ubic: str) -> str:
    u = ubic.upper()
    if "NUEVO" in u:
        return "Edificio Nuevo"
    if "ANTIGUO" in u:
        return "Edificio Antiguo"
    if "CAD" in u.split():
        return "CAD"
    return "Otras ubicaciones"


def _piso(ubic: str):
    u = ubic.upper()
    m = re.search(r"PISO\s*(\d+)", u)
    if m:
        return int(m.group(1))
    m = re.search(r"OF\s*:?\s*(\d)\d{2}", u) or re.search(r"\b(\d)\d{2}\s*-\s*\d{3}\b", u)
    return int(m.group(1)) if m else None


def _nombre_corto(ubic: str) -> str:
    s = re.sub(r"(?i)^\s*concejo\s*", "", ubic)
    s = re.sub(r"(?i)edif\s*", "Edif. ", s)
    s = re.sub(r"\s+", " ", s).strip(" -")
    return s or ubic


# ----------------------------------------------------------------------------
# Lectura principal
# ----------------------------------------------------------------------------
def leer_excel(contenido: bytes) -> DatosToner:
    wb = openpyxl.load_workbook(io.BytesIO(contenido), data_only=True)
    ws = wb.worksheets[0]
    for h in wb.worksheets:  # preferir la hoja que tenga "Ubicación" en el encabezado
        if any(_txt(c.value).upper().startswith("UBICACI") for r in h.iter_rows(max_row=10) for c in r):
            ws = h
            break
    filas = [list(r) for r in ws.iter_rows(values_only=True)]

    # 1) Fila de encabezados
    f_enc = next((i for i, f in enumerate(filas[:20])
                  if any(_txt(v).upper().startswith("UBICACI") for v in f)), None)
    if f_enc is None:
        raise ValueError("No se encontró la fila de encabezados (Ubicación, IP, Marca, ...).")
    enc = [_txt(v).upper() for v in filas[f_enc]]

    col_fija = {}
    for j, t in enumerate(enc):
        if t.startswith("UBICACI"):
            col_fija["ubicacion"] = j
        elif t == "IP":
            col_fija["ip"] = j
        elif t == "MARCA":
            col_fija["marca"] = j
        elif t == "MODELO":
            col_fija["modelo"] = j
        elif t in ("SERIE", "SERIAL", "NO. SERIE"):
            col_fija["serie"] = j

    # 2) Bloques de cortes: columna "contador" con una fecha encima
    inicios = []
    for j, t in enumerate(enc):
        if CAMPOS_BLOQUE.get(t) == "contador":
            fecha = next((_fecha(filas[i][j]) for i in range(f_enc - 1, -1, -1)
                          if j < len(filas[i]) and isinstance(filas[i][j], datetime)), pd.NaT)
            inicios.append((j, fecha))
    bloques = []
    con_fecha = [(j, f) for j, f in inicios if pd.notna(f)]
    if not con_fecha:  # sin fechas: usar todos los bloques menos el último (diferencia)
        con_fecha = [(j, pd.NaT) for j, _ in (inicios[:-1] if len(inicios) > 1 else inicios)]
    for k, (ini, fecha) in enumerate(con_fecha):
        fin = con_fecha[k + 1][0] if k + 1 < len(con_fecha) else len(enc)
        cols = {}
        for j in range(ini, fin):
            campo = CAMPOS_BLOQUE.get(enc[j])
            if campo and (campo != "contador" or j == ini):
                cols.setdefault(campo, j)
        bloques.append(dict(fecha=fecha if pd.notna(fecha) else pd.NaT, cols=cols, orden=k))
    if not bloques:
        raise ValueError("No se encontraron columnas de contadores / tóner.")

    # 3) Recorrer filas: una impresora por fila con IP o serie; las filas siguientes sin IP
    #    son continuación (canales de color, kits extra, notas).
    def val(fila, j):
        return fila[j] if j is not None and j < len(fila) else None

    impresoras = []
    actual = None
    for i in range(f_enc + 1, len(filas)):
        fila = filas[i]
        ubic = _txt(val(fila, col_fija.get("ubicacion")))
        ip = _txt(val(fila, col_fija.get("ip")))
        serie = _txt(val(fila, col_fija.get("serie")))
        if ip or serie:
            actual = dict(fila_excel=i + 1, ubicacion=ubic, ip=ip,
                          marca=_txt(val(fila, col_fija.get("marca"))),
                          modelo=_txt(val(fila, col_fija.get("modelo"))), serie=serie,
                          nota="", cortes=[dict() for _ in bloques])
            impresoras.append(actual)
        elif actual is None:
            continue
        elif ubic:
            actual["nota"] = (actual["nota"] + " " + ubic).strip()

        for b, reg in zip(bloques, actual["cortes"]):
            c = b["cols"]
            if ip or serie:
                reg["contador"] = _num(val(fila, c.get("contador")))
                reg["duplex"] = _num(val(fila, c.get("duplex")))
                reg["fecha_toner"] = _fecha(val(fila, c.get("fecha_toner")))
                reg["fecha_kit"] = _fecha(val(fila, c.get("fecha_kit")))
                reg["kit_alim"] = _pct(val(fila, c.get("kit_alim")))
            # Tóner (numérico o por canal)
            t = val(fila, c.get("toner"))
            if t not in (None, ""):
                m = PAT_CANAL.match(str(t)) if isinstance(t, str) else None
                if m:
                    reg[CANALES[m.group(1).upper()]] = float(m.group(2).replace(",", "."))
                    reg["es_color"] = True
                elif ip or serie:
                    reg["negro"] = _pct(t)
            # Kits (numérico o texto "KIT FUSOR 90%")
            k = val(fila, c.get("kit_mant"))
            if k not in (None, ""):
                m = PAT_KIT.search(str(k)) if isinstance(k, str) else None
                if m:
                    nombre = m.group(1).title()
                    reg.setdefault("kits_extra", {})[nombre] = float(m.group(2).replace(",", "."))
                    if "kit_mant" not in reg or pd.isna(reg.get("kit_mant")):
                        reg["kit_mant"] = float(m.group(2).replace(",", "."))
                    else:
                        reg["kit_mant"] = min(reg["kit_mant"], float(m.group(2).replace(",", ".")))
                elif ip or serie:
                    reg["kit_mant"] = _pct(k)

    # 4) Tabla larga de lecturas
    filas_l = []
    for n, imp in enumerate(impresoras):
        for b, reg in zip(bloques, imp["cortes"]):
            colores = [reg.get(x, np.nan) for x in ("cian", "magenta", "amarillo")]
            es_color = bool(reg.get("es_color")) or "COLOR" in imp["marca"].upper()
            niveles = [reg.get("negro", np.nan)] + (colores if es_color else [])
            niveles = [x for x in niveles if pd.notna(x)]
            kits = reg.get("kits_extra", {})
            filas_l.append(dict(
                id=n, corte=b["orden"], fecha=b["fecha"],
                contador=reg.get("contador", np.nan), duplex=reg.get("duplex", np.nan),
                negro=reg.get("negro", np.nan), cian=colores[0], magenta=colores[1], amarillo=colores[2],
                toner_min=min(niveles) if niveles else np.nan,
                kit_mant=reg.get("kit_mant", np.nan), kit_alim=reg.get("kit_alim", np.nan),
                kits_detalle=", ".join(f"{k_} {v:.0f}%" for k_, v in kits.items()),
                fecha_toner=reg.get("fecha_toner", pd.NaT), fecha_kit=reg.get("fecha_kit", pd.NaT),
                es_color=es_color))
    lecturas = pd.DataFrame(filas_l)

    base = pd.DataFrame([{k: v for k, v in imp.items() if k != "cortes"} for imp in impresoras])
    base["id"] = range(len(base))
    base["edificio"] = base["ubicacion"].map(_edificio)
    base["piso"] = base["ubicacion"].map(_piso)
    base["nombre"] = base["ubicacion"].map(_nombre_corto)
    dup = base["nombre"].duplicated(keep=False)
    base.loc[dup, "nombre"] = base.loc[dup, "nombre"] + " (" + base.loc[dup, "ip"] + ")"
    base["tipo"] = np.where(lecturas.groupby("id")["es_color"].any().reindex(base["id"]).values,
                            "Color", "Monocromática")
    base["equipo"] = (base["marca"].str.replace(r"(?i)\s*color", "", regex=True).str.upper() + " " +
                      base["modelo"]).str.strip()

    cortes = [b["fecha"] for b in bloques]
    return DatosToner(_resumen(base, lecturas, cortes), lecturas.merge(
        base[["id", "nombre", "edificio"]], on="id"), cortes)


# ----------------------------------------------------------------------------
# Cálculos
# ----------------------------------------------------------------------------
def estado_toner(nivel: float) -> tuple[str, str]:
    """(estado, color) según el nivel de tóner en %."""
    if pd.isna(nivel):
        return "SIN DATO", "#9AA5B4"
    if nivel <= UMBRAL_CRITICO:
        return "CRÍTICO", "#D64545"
    if nivel <= UMBRAL_BAJO:
        return "BAJO", "#F2B705"
    if nivel <= UMBRAL_MEDIO:
        return "MEDIO", "#8DB8F0"
    return "ÓPTIMO", "#3BAA4A"


ORDEN_ESTADO = ["CRÍTICO", "BAJO", "MEDIO", "ÓPTIMO", "SIN DATO"]


def _resumen(base: pd.DataFrame, lect: pd.DataFrame, cortes: list) -> pd.DataFrame:
    """Último corte vs. corte anterior para cada impresora."""
    ult = lect[lect["corte"] == lect["corte"].max()].set_index("id")
    ant = (lect[lect["corte"] == lect["corte"].max() - 1].set_index("id")
           if lect["corte"].max() > 0 else ult.iloc[0:0])
    r = base.set_index("id").copy()
    for c in ["contador", "duplex", "negro", "cian", "magenta", "amarillo", "toner_min",
              "kit_mant", "kit_alim", "kits_detalle", "fecha_toner", "fecha_kit"]:
        r[c] = ult[c]
    for c in ["contador", "duplex", "toner_min", "negro", "kit_mant"]:
        r[c + "_ant"] = ant[c] if c in ant else np.nan

    r["paginas"] = (r["contador"] - r["contador_ant"]).where(lambda s: s >= 0)
    r["paginas_duplex"] = (r["duplex"] - r["duplex_ant"]).where(lambda s: s >= 0)
    r["pct_duplex"] = np.where(r["paginas"] > 0, r["paginas_duplex"] / r["paginas"] * 100, np.nan)
    r["var_toner"] = r["toner_min"] - r["toner_min_ant"]
    r["cambio_toner"] = (r["negro"] - r["negro_ant"] >= SUBIDA_CAMBIO) | r["fecha_toner"].notna()
    r["cambio_kit"] = (r["kit_mant"] - r["kit_mant_ant"] >= SUBIDA_CAMBIO) | r["fecha_kit"].notna()
    r["sin_lectura"] = r["contador"].isna()

    dias = ((cortes[-1] - cortes[-2]).days if len(cortes) > 1 and pd.notna(cortes[-1])
            and pd.notna(cortes[-2]) else 30) or 30
    r["paginas_dia"] = r["paginas"] / dias
    # Estimación: páginas por punto % de tóner gastado en el periodo (solo si bajó el nivel)
    gasto = (r["toner_min_ant"] - r["toner_min"]).where(lambda s: s > 0)
    r["pag_por_pct"] = r["paginas"] / gasto
    r["pag_restantes"] = r["pag_por_pct"] * r["toner_min"]
    r["dias_restantes"] = np.where(r["paginas_dia"] > 0, r["pag_restantes"] / r["paginas_dia"], np.nan)

    est = r["toner_min"].map(estado_toner)
    r["estado"] = est.map(lambda t: t[0])
    r["color_estado"] = est.map(lambda t: t[1])
    r.loc[r["sin_lectura"] & r["toner_min"].isna(), "estado"] = "SIN DATO"
    r["dias_periodo"] = dias
    return r.reset_index()


def por_edificio(imp: pd.DataFrame) -> pd.DataFrame:
    g = (imp.groupby("edificio")
            .agg(impresoras=("id", "count"), paginas=("paginas", "sum"),
                 duplex=("paginas_duplex", "sum"),
                 criticas=("estado", lambda s: s.isin(["CRÍTICO", "BAJO"]).sum()),
                 toner_prom=("toner_min", "mean"))
            .reset_index().sort_values("paginas", ascending=False))
    g["pct_duplex"] = np.where(g["paginas"] > 0, g["duplex"] / g["paginas"] * 100, np.nan)
    return g


def conteo_estados(imp: pd.DataFrame) -> pd.DataFrame:
    c = imp["estado"].value_counts().reindex(ORDEN_ESTADO, fill_value=0)
    colores = {e: estado_toner(v)[1] for e, v in
               zip(ORDEN_ESTADO, [5, 20, 40, 90, np.nan])}
    return pd.DataFrame({"estado": c.index, "impresoras": c.values,
                         "color": [colores[e] for e in c.index]})
