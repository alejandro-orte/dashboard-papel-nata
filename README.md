# Dashboard de Consumo de Papel – Concejo de Bogotá

## Instalación
```bash
pip install -r requirements.txt
streamlit run app.py
```
Pon `app.py` y `procesamiento.py` en la misma carpeta. En la barra lateral carga el archivo `ENTREGA_PAPEL_*.xlsx`.

## Qué lee del Excel (hoja ENTREGA)
- **B2 / C2**: resmas ingresadas de carta y oficio (se pueden ajustar en la barra lateral, en "Inventario ingresado").
- **Bloques de entregas** con `FECHA, CASO, CARTA, OFICIO, CONTADOR C, CONTADOR O, IMPRESORA`, uno por sede.
  El nombre de la sede es la celda encima de "FECHA" (CONCEJO, CAD). Si agregan otra sede con el mismo formato, se detecta sola.
- Cada `IMPRESORA` con formato **"OFICINA ###"** se toma como **UAN**; las demás se toman como **dependencias**.

## Reglas de cálculo
- Promedio de consumo: resmas entregadas en los últimos N días (90 por defecto, ajustable).
- Días de cobertura = inventario actual ÷ consumo diario promedio.
- Semáforo: ≤ 60 días **CRÍTICO**, ≤ 120 días **ATENCIÓN**, más de 120 **ÓPTIMO** (se cambia en `procesamiento.clasificar_cobertura`).
