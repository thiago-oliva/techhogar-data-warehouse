DELETE FROM etl_log
WHERE estado = 'fallido'
AND fecha_ejecucion < NOW() - INTERVAL '30 days';

INSERT INTO dim_medio_pago (id_medio_pago, descripcion)
VALUES (4,'MercadoPago');

UPDATE dim_producto
SET precio_actual = 899999.99
WHERE id_producto = 10;

SELECT *
FROM dim_cliente
WHERE id_cliente = 1;

SELECT *
FROM fact_ventas
WHERE id_producto = 8
AND id_cliente = 1;
