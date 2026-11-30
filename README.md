# Dashboard de Consumo de Papel y Tóner – Concejo de Bogotá

## Instalación
```bash
pip install -r requirements.txt
streamlit run app.py
```
Pon `app.py`, `procesamiento.py` y `toner.py` en la misma carpeta.

En la barra lateral hay dos cargadores y un selector de vista **📄 Papel / 🖨️ Tóner**:
- **Archivo de papel**: `ENTREGA_PAPEL_*.xlsx`
- **Archivo de tóner**: `contadores_*.xlsx` (contadores y consumibles por impresora)

Los dos archivos quedan cargados al cambiar de vista.

## Papel – qué lee del Excel (hoja ENTREGA)
- **B2 / C2**: resmas ingresadas de carta y oficio (se pueden ajustar en la barra lateral, en "Inventario ingresado").
- **Bloques de entregas** con `FECHA, CASO, CARTA, OFICIO, CONTADOR C, CONTADOR O, IMPRESORA`, uno por sede.
  El nombre de la sede es la celda encima de "FECHA" (CONCEJO, CAD). Si agregan otra sede con el mismo formato, se detecta sola.
- Cada `IMPRESORA` con formato **"OFICINA ###"** se toma como **UAN**; las demás se toman como **dependencias**.

### Reglas de cálculo (papel)
- Promedio de consumo: resmas entregadas en los últimos N días (90 por defecto, ajustable).
- Días de cobertura = inventario actual ÷ consumo diario promedio.
- Semáforo: ≤ 60 días **CRÍTICO**, ≤ 120 días **ATENCIÓN**, más de 120 **ÓPTIMO** (se cambia en `procesamiento.clasificar_cobertura`).

## Tóner – qué lee del Excel (`toner.py`)
- Encabezados: `Ubicación, IP, Marca, Modelo, serie` y luego **un bloque por lectura** con
  `DIFERENCIA CONTADORES (contador total), DUPLEX, TONER, FECHA CAMBIO TONER, KIT MANTENIMIENTO, FECHA CAMBIO KIT, KIT ALIMENTADOR DOCUMENTOS`.
- La **fecha de la lectura** va en la fila 1, encima de cada bloque. Si agregan una lectura nueva (otro bloque a la derecha) se detecta sola; se compara siempre la última con la anterior.
- La última columna "DIFERENCIA CONTADORES" sin fecha se ignora (se recalcula).
- Niveles en decimal (0,8 = 80%) o texto. Impresoras a color: `N--> 50%` y en las filas siguientes `C-->`, `M-->`, `Y-->`. Kits como `KIT FUSOR 90%`.
- Una fila sin IP ni serie pero con texto en Ubicación se guarda como **nota** de la impresora anterior (ej. "VALIDAR NOHEMI").
- Edificio según la ubicación: "Edif Nuevo", "Edif Antiguo", "CAD"; otras quedan en "Otras ubicaciones".

### Reglas de cálculo (tóner)
- Páginas del periodo = contador última lectura − contador lectura anterior (igual para dúplex).
- Estado del tóner (en las de color, el cartucho más bajo): ≤ 10% **CRÍTICO**, ≤ 25% **BAJO**, ≤ 50% **MEDIO**, más **ÓPTIMO** (constantes al inicio de `toner.py`).
- Cambio de tóner detectado: el nivel subió ≥ 30 puntos entre lecturas o hay fecha de cambio.
- Días estimados de tóner (aproximado): páginas por punto % gastado × nivel actual ÷ páginas por día. Solo si el nivel bajó entre lecturas.

### Pantalla de tóner
1. **Resumen**: indicadores, estado del tóner, páginas por edificio, top 10, prioridad de reemplazo y alertas.
2. **Nivel de tóner**: nivel de todas las impresoras, cartuchos de las de color, cambios detectados, promedio por edificio.
3. **Impresión**: ranking de páginas (simple / dúplex), páginas por piso y uso de dúplex.
4. **Kits**: kit de mantenimiento y alimentador de documentos.
5. **Detalle por impresora**: tabla completa con búsqueda y descarga CSV.
