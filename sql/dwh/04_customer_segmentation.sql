SELECT
    CASE
        WHEN total_compras > 4000000 THEN 'Alto valor'
        WHEN total_compras > 3000000 THEN 'Valor medio'
        ELSE 'Bajo valor'
    END AS segmento,
    COUNT(*) AS num_clientes
FROM (
    SELECT fv.id_cliente,
           SUM(fv.monto_total) AS total_compras
    FROM public.fact_ventas fv
    GROUP BY fv.id_cliente
) AS resumen_clientes
GROUP BY segmento;
