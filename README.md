# ETL_inventario
## Flujo del proceso
 
1. **Extracción:** lee `datos_inventario_sucio.csv` (separado por `;`) y verifica las columnas obligatorias.
2. **Deduplicación:** elimina las filas duplicadas exactas.
3. **Transformación:**
   - Quita espacios sobrantes en SKU, producto y proveedor.
   - Unifica categorías y estados (mayúsculas, tildes y sinónimos).
   - Convierte fechas, stock y costos (incluido el símbolo `S/`).
   - Calcula `anio_mes` y `valor_inventario`.
4. **Validación:** registra los motivos de rechazo de cada fila.
5. **Carga:** exporta los resultados a archivos CSV.
 
## Reglas de validación
 
Un registro se rechaza si tiene:
 
- SKU o proveedor vacío
- Fecha de ingreso inválida
- Stock vacío, no numérico o negativo
- Costo unitario vacío, no numérico o menor o igual a cero
- Categoría o estado no reconocido
 
## Datos de entrada
 
Columnas requeridas: `sku`, `fecha_ingreso`, `categoria`, `producto`, `stock`, `costo_unitario`, `proveedor`, `estado`.
 
Formatos de fecha aceptados: `AAAA-MM-DD`, `DD/MM/AAAA` y `AAAA/MM/DD`.
 
## Archivos generados
 
| Archivo | Contenido |
|---|---|
| `salida_productos_limpios.csv` | Registros válidos y normalizados |
| `salida_resumen_inventario.csv` | Productos, stock, valor y costo promedio por categoría |
| `salida_registros_rechazados.csv` | Registros rechazados y sus motivos |
| `salida_calidad_datos.csv` | Totales y porcentaje de rechazo |
 
## Cómo ejecutarlo
 
Necesitas Python 3 y pandas. Coloca el CSV de entrada en la misma carpeta que el script.
 
```bash
pip install pandas
python etl_inventario.py
```
 
## Tecnologías
 
Python y pandas.
