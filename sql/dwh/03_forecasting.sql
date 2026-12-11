-- Predicción de ventas: promedio móvil de los 3 meses anteriores.
-- El mes a predecir (2026-07) se agrega como fila con total NULL.
WITH ventas_mensuales AS (
    SELECT dt.anio, dt.mes, SUM(fv.monto_total) AS total_ventas
    FROM public.fact_ventas fv
    JOIN public.dim_tiempo dt ON fv.id_tiempo = dt.id_tiempo
    GROUP BY dt.anio, dt.mes
),
con_proximo AS (
    SELECT anio, mes, total_ventas FROM ventas_mensuales
    UNION ALL
    SELECT 2026, 7, NULL
),
con_prediccion AS (
    SELECT anio, mes, total_ventas,
           AVG(total_ventas) OVER (
               ORDER BY anio, mes
               ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING
           ) AS prediccion_proximo_mes
    FROM con_proximo
)
SELECT *
FROM con_prediccion
WHERE anio = 2026 AND mes IN (6, 7)
ORDER BY anio, mes;
