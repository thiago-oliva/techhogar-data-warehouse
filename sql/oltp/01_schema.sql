-- Tablas de estados y catálogos
CREATE TABLE "EstadoPedido" (
  "id_estado" SERIAL PRIMARY KEY,
  "descripcion" VARCHAR(255) NOT NULL
);

CREATE TABLE "EstadoOrdenDeCompra" (
  "id_estado_orden" SERIAL PRIMARY KEY,
  "descripcion" VARCHAR(255) NOT NULL
);

CREATE TABLE "EstadoReclamo" (
  "id_estado" SERIAL PRIMARY KEY,
  "descripcion" VARCHAR(255) NOT NULL
);

CREATE TABLE "MediosPago" (
  "id_medio_pago" SERIAL PRIMARY KEY,
  "descripcion" VARCHAR(255) NOT NULL
);

CREATE TABLE "Categorias" (
  "id_categoria" SERIAL PRIMARY KEY,
  "nombre_categoria" VARCHAR(255) NOT NULL
);

CREATE TABLE "Marca" (
  "id_marca" SERIAL PRIMARY KEY,
  "nombre_marca" VARCHAR(255) NOT NULL
);

CREATE TABLE "Clientes" (
  "id_cliente" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "dni" VARCHAR(20) UNIQUE NOT NULL,
  "email" VARCHAR(255) UNIQUE NOT NULL,
  "telefono" VARCHAR(50) NOT NULL,
  "direccion" TEXT NOT NULL
);

CREATE TABLE "Proveedores" (
  "id_proveedor" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "contacto" VARCHAR(255),
  "telefono" VARCHAR(50)
);

CREATE TABLE "Transportistas" (
  "id_transportista" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "contacto" VARCHAR(255),
  "telefono" VARCHAR(50)
);

CREATE TABLE "Depositos" (
  "id_deposito" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "direccion" TEXT NOT NULL
);

CREATE TABLE "Productos" (
  "id_producto" SERIAL PRIMARY KEY,
  "nombre" VARCHAR(255) NOT NULL,
  "descripcion" TEXT NOT NULL,
  "id_categoria" INTEGER NOT NULL REFERENCES "Categorias"("id_categoria"),
  "id_marca" INTEGER NOT NULL REFERENCES "Marca"("id_marca"),
  "precio" NUMERIC(12,2) NOT NULL
);

CREATE TABLE "StockActual" (
  "id_stock" SERIAL PRIMARY KEY,
  "id_producto" INTEGER NOT NULL REFERENCES "Productos"("id_producto"),
  "id_deposito" INTEGER NOT NULL REFERENCES "Depositos"("id_deposito"),
  "cantidad" INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE "OrdenDeCompra" (
  "id_orden_compra" SERIAL PRIMARY KEY,
  "id_stock" INTEGER REFERENCES "StockActual"("id_stock"),
  "id_proveedor" INTEGER REFERENCES "Proveedores"("id_proveedor"),
  "fecha_pedido" TIMESTAMP NOT NULL,
  "fecha_pago" TIMESTAMP,
  "cantidad" INTEGER NOT NULL,
  "id_estado_orden" INTEGER REFERENCES "EstadoOrdenDeCompra"("id_estado_orden")
);

CREATE TABLE "Pedidos" (
  "id_pedido" SERIAL PRIMARY KEY,
  "id_cliente" INTEGER NOT NULL REFERENCES "Clientes"("id_cliente"),
  "fecha" TIMESTAMP NOT NULL,
  "id_estado" INTEGER NOT NULL REFERENCES "EstadoPedido"("id_estado")
);

CREATE TABLE "Linea_pedido" (
  "id_linea_pedido" SERIAL PRIMARY KEY,
  "id_pedido" INTEGER NOT NULL REFERENCES "Pedidos"("id_pedido"),
  "id_producto" INTEGER NOT NULL REFERENCES "Productos"("id_producto"),
  "cantidad" INTEGER NOT NULL,
  "precio_unitario" NUMERIC(12,2) NOT NULL
);

CREATE TABLE "Facturas" (
  "id_factura" SERIAL PRIMARY KEY,
  "id_pedido" INTEGER NOT NULL REFERENCES "Pedidos"("id_pedido"),
  "fecha_emision" TIMESTAMP NOT NULL,
  "total" NUMERIC(12,2) NOT NULL
);

CREATE TABLE "Linea_factura" (
  "id_linea_factura" SERIAL PRIMARY KEY,
  "id_factura" INTEGER NOT NULL REFERENCES "Facturas"("id_factura"),
  "id_producto" INTEGER NOT NULL REFERENCES "Productos"("id_producto"),
  "cantidad" INTEGER NOT NULL,
  "precio_unitario" NUMERIC(12,2) NOT NULL
);

CREATE TABLE "Pagos" (
  "id_pago" SERIAL PRIMARY KEY,
  "id_factura" INTEGER NOT NULL REFERENCES "Facturas"("id_factura"),
  "id_medio_pago" INTEGER NOT NULL REFERENCES "MediosPago"("id_medio_pago"),
  "monto" NUMERIC(12,2) NOT NULL,
  "fecha_pago" TIMESTAMP NOT NULL
);

CREATE TABLE "Entregas" (
  "id_entrega" SERIAL PRIMARY KEY,
  "id_pedido" INTEGER NOT NULL REFERENCES "Pedidos"("id_pedido"),
  "id_transportista" INTEGER NOT NULL REFERENCES "Transportistas"("id_transportista"),
  "nro_seguimiento" VARCHAR(100),
  "fecha_estimada" TIMESTAMP,
  "fecha_entrega" TIMESTAMP
);

CREATE TABLE "Reclamos" (
  "id_reclamo" SERIAL PRIMARY KEY,
  "id_cliente" INTEGER NOT NULL REFERENCES "Clientes"("id_cliente"),
  "id_pedido" INTEGER NOT NULL REFERENCES "Pedidos"("id_pedido"),
  "descripcion" TEXT NOT NULL,
  "fecha" TIMESTAMP NOT NULL,
  "id_estado" INTEGER REFERENCES "EstadoReclamo"("id_estado")
);

CREATE TABLE "Resenias" (
  "id_resenia" SERIAL PRIMARY KEY,
  "id_producto" INTEGER NOT NULL REFERENCES "Productos"("id_producto"),
  "id_cliente" INTEGER NOT NULL REFERENCES "Clientes"("id_cliente"),
  "puntuacion" SMALLINT NOT NULL CHECK (puntuacion BETWEEN 1 AND 5),
  "fecha" TIMESTAMP NOT NULL
);
