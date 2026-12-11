# TechHogar: Data Warehouse y dashboard comercial

Trabajo práctico universitario en equipo (Licenciatura en Ciencia de Datos, UNSAM), finalizado en junio de 2026.
**Todos los datos son simulados.** TechHogar S.A. es una empresa ficticia de retail de electrodomésticos, tecnología y muebles.

El sistema transaccional de la empresa (PostgreSQL) no permite análisis histórico ni cruzar fuentes. Este proyecto construye un Data Warehouse con modelo estrella que integra dos fuentes, PostgreSQL y MongoDB, mediante un ETL en Python, y un dashboard en Power BI para responder preguntas de negocio.

Mi Rol en el equipo fue principalmente hacer todo el dashboard en Power BI y hacer las conexiones entre Power BI y las bases de datos en Supabase. También participe en las demás tareas a lo largo de todo el proyecto.

![Dashboard de Power BI](docs/dashboard.png)

## Arquitectura

```mermaid
flowchart LR
    A[(Supabase OLTP<br/>pedidos, clientes,<br/>facturas, entregas)] --> E[ETL Python<br/>pandas]
    B[(MongoDB Atlas<br/>especificaciones,<br/>reclamos, reseñas)] --> E
    E --> D[(Supabase DWH<br/>modelo estrella)]
    E --> L[(MongoDB<br/>etl_logs)]
    D --> P[Power BI]
```

- **Fuente estructurada:** PostgreSQL en Supabase con el sistema operacional (pedidos, líneas, facturas, pagos, entregas, reclamos, reseñas).
- **Fuente semiestructurada:** MongoDB Atlas con especificaciones técnicas por categoría (los campos cambian según el producto), historial de estados de reclamos y comentarios de reseñas.
- **ETL:** script en Python (`psycopg2`, `pymongo`, `pandas`). El staging ocurre en memoria, en DataFrames.
- **Destino:** proyecto Supabase separado, con el modelo estrella.
- **Visualización:** Power BI Desktop conectado al DWH.

## Modelo de datos

Modelo estrella con una tabla de hechos, `fact_ventas` (una fila por línea de venta), y cinco dimensiones: `dim_tiempo`, `dim_producto`, `dim_cliente`, `dim_medio_pago` y `dim_transportista`. Además, `etl_log` registra cada ejecución.

Las medidas derivadas se calculan en el ETL: monto total, presencia de reclamo, cantidad de estados del reclamo (desde MongoDB), puntuación promedio de reseñas, sentimiento de la reseña y días de demora de entrega.

## Qué hace el ETL (`etl/techhogar_etl.py`)

1. **Extrae** de PostgreSQL solo los pedidos posteriores a la última ejecución exitosa registrada en `etl_log`.
2. **Extrae** de MongoDB las especificaciones, el historial de reclamos y los comentarios de reseñas.
3. **Transforma:** une pedidos, facturas, pagos, entregas y reclamos, calcula las métricas derivadas, arma la dimensión tiempo a partir de las fechas de venta y resume las especificaciones de cada producto.
4. **Carga** las dimensiones con `INSERT ... ON CONFLICT DO UPDATE` y luego la tabla de hechos.
5. **Registra** el resultado de cada ejecución en `etl_log` (PostgreSQL) y en la colección `etl_logs` (MongoDB).

## Consultas analíticas (`sql/dwh/`)

- `03_forecasting.sql`: predicción de ventas con promedio móvil de tres meses (función de ventana).
- `04_customer_segmentation.sql`: segmentación de clientes por monto acumulado de compras (`CASE` sobre una subconsulta).
- `02_crud_queries.sql`: ejemplos de inserción, actualización, eliminación y búsqueda por una y dos claves.

## Dashboard

Preguntas de negocio que responde: qué productos se venden más, cómo varían las ventas por mes y categoría, qué medios de pago se usan, qué productos concentran reclamos y cuál es la puntuación promedio. Con los datos simulados del primer semestre de 2026, el tablero muestra:

- Ingresos totales de 25,31 millones de pesos y puntuación promedio de 4,24.
- Los productos más vendidos son el Calefactor Peabody (18 unidades) y el Ventilador Liliana (13), ambos de Climatización.
- Las ventas de calefactores y ventiladores muestran estacionalidad: ventiladores en verano y calefactores desde mayo.
- MercadoPago concentra el 58 % de las operaciones, seguido por tarjeta de débito (29 %) y tarjeta de crédito (13 %).

El informe completo del trabajo está en [`docs/informe_trabajo_practico.pdf`](docs/informe_trabajo_practico.pdf).

## Cómo correrlo

Requiere Python 3.10 o superior, dos proyectos Supabase (OLTP y DWH) y un cluster de MongoDB Atlas.

```bash
git clone <url-del-repo>
cd techhogar-data-warehouse
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # completar con tus credenciales
```

1. En el proyecto OLTP, ejecutar `sql/oltp/01_schema.sql` y `02_enable_rls.sql`, y cargar los datos de prueba.
2. En el proyecto DWH, ejecutar `sql/dwh/01_schema.sql`.
3. En MongoDB, importar los archivos de `mongodb/collections/` (ver `mongodb/README.md`).
4. Ejecutar el ETL:

```bash
python etl/techhogar_etl.py
```

## Estructura

```
etl/        script del proceso ETL
sql/oltp/   esquema del sistema operacional
sql/dwh/    esquema del DWH y consultas analíticas
mongodb/    colecciones de ejemplo y descripción de los logs
docs/       captura del dashboard e informe del trabajo
```

## Limitaciones conocidas

- Los datos de prueba del sistema operacional no están incluidos en el repositorio.
- El script se ejecuta a mano: no incluye un programador de tareas (cron, GitHub Actions u otro).
- La tabla de hechos se carga solo con inserciones. Reejecutar el ETL sobre el mismo rango de fechas duplicaría filas.
- `dim_medio_pago` define la columna `tipo` como obligatoria, pero el ETL solo carga `id_medio_pago` y `descripcion`.
- El análisis de sentimiento del ETL usa listas de palabras simples. No es un modelo de lenguaje.
