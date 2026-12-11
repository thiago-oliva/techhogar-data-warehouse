-- DWH schema + RLS
CREATE TABLE "dim_tiempo" (
  "id_tiempo" SERIAL PRIMARY KEY,
  "fecha" DATE UNIQUE NOT NULL,
  "anio" INTEGER NOT NULL,
  "trimestre" INTEGER NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
  "mes" INTEGER NOT NULL CHECK (mes BETWEEN 1 AND 12),
  "nombre_mes" VARCHAR(20) NOT NULL,
  "semana" INTEGER NOT NULL,
  "dia" INTEGER NOT NULL CHECK (dia BETWEEN 1 AND 31),
  "nombre_dia" VARCHAR(20) NOT NULL,
  "es_fin_semana" BOOLEAN NOT NULL
);

CREATE TABLE "dim_producto" (
  "id_producto" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "categoria" VARCHAR(255) NOT NULL,
  "marca" VARCHAR(255) NOT NULL,
  "precio_actual" NUMERIC(12,2) NOT NULL,
  "especificacion_resumen" VARCHAR(255)
);

CREATE TABLE "dim_cliente" (
  "id_cliente" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "dni" VARCHAR(20) NOT NULL,
  "email" VARCHAR(255) NOT NULL,
  "direccion" TEXT NOT NULL
);

CREATE TABLE "dim_medio_pago" (
  "id_medio_pago" SERIAL PRIMARY KEY,
  "descripcion" VARCHAR(255) NOT NULL,
  "tipo" VARCHAR(50) NOT NULL
);

CREATE TABLE "dim_transportista" (
  "id_transportista" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "contacto" VARCHAR(255)
);

CREATE TABLE "fact_ventas" (
  "id_hecho" SERIAL PRIMARY KEY,
  "id_tiempo" INTEGER NOT NULL REFERENCES "dim_tiempo"("id_tiempo"),
  "id_producto" INTEGER NOT NULL REFERENCES "dim_producto"("id_producto"),
  "id_cliente" INTEGER NOT NULL REFERENCES "dim_cliente"("id_cliente"),
  "id_medio_pago" INTEGER NOT NULL REFERENCES "dim_medio_pago"("id_medio_pago"),
  "id_transportista" INTEGER NOT NULL REFERENCES "dim_transportista"("id_transportista"),
  "cantidad" INTEGER NOT NULL,
  "precio_unitario" NUMERIC(12,2) NOT NULL,
  "monto_total" NUMERIC(12,2) NOT NULL,
  "tiene_reclamo" BOOLEAN NOT NULL DEFAULT false,
  "dias_demora_entrega" INTEGER,
  "puntuacion_resenia" SMALLINT,
  "sentimiento_resenia" VARCHAR(20),
  "cant_estados_reclamo" SMALLINT
);

CREATE TABLE "etl_log" (
  "id_log" SERIAL PRIMARY KEY,
  "fecha_ejecucion" TIMESTAMP NOT NULL DEFAULT NOW(),
  "estado" VARCHAR(20) NOT NULL,
  "filas_fact_ventas" INTEGER,
  "filas_dim_producto" INTEGER,
  "filas_dim_cliente" INTEGER,
  "detalle_error" TEXT
);

ALTER TABLE "dim_tiempo" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "dim_producto" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "dim_cliente" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "dim_medio_pago" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "dim_transportista" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "fact_ventas" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "etl_log" ENABLE ROW LEVEL SECURITY;
