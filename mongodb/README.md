# MongoDB

Base `techhogar` en MongoDB Atlas. Datos simulados.

| Colección | Contenido | Documentos de ejemplo |
|---|---|---|
| `especificaciones_productos` | Especificaciones técnicas, con campos distintos según la categoría | 10 |
| `reclamos_detalle` | Historial de estados de cada reclamo (estado, fecha, comentario) | 5 |
| `resenias_comentarios` | Texto de la reseña y sentimiento | 15 |
| `etl_logs` | Una entrada por ejecución del ETL (fecha, estado, filas cargadas, error) | no incluidos |

Los logs del ETL no se publican porque contienen rutas del equipo donde se ejecutó el script.
Cada ejecución del ETL inserta un documento con esta forma:

```json
{
  "fecha_ejecucion": "2026-06-08T01:33:22",
  "estado": "exitoso",
  "filas_cargadas": { "fact_ventas": 0, "dim_producto": 0, "dim_cliente": 0 },
  "detalle_error": null
}
```

Los archivos de `collections/` se pueden importar con `mongoimport --jsonArray` o desde MongoDB Compass.
