import os
import traceback
from datetime import datetime
from pathlib import Path

import pandas as pd
import psycopg2
from pymongo import MongoClient
from dotenv import load_dotenv

env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

PG_OLTP_URL = os.getenv("PG_OLTP_URL")
PG_DWH_URL = os.getenv("PG_DWH_URL")
MONGO_URL = os.getenv("MONGO_URL")
MONGO_DB = os.getenv("MONGO_DB")


def conectar_postgres(url):
    return psycopg2.connect(url)

def conectar_mongo():
    client = MongoClient(MONGO_URL)
    return client[MONGO_DB]

# ============================================================
# LOGS
# ============================================================

def registrar_log_postgres(
    conn,
    estado,
    filas_fact,
    filas_prod,
    filas_cli,
    error=None
):
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO public.etl_log
            (
                fecha_ejecucion,
                estado,
                filas_fact_ventas,
                filas_dim_producto,
                filas_dim_cliente,
                detalle_error
            )
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (
            datetime.now(),
            estado,
            filas_fact,
            filas_prod,
            filas_cli,
            error
        ))
    conn.commit()

def registrar_log_mongo(
    db,
    estado,
    filas_fact,
    filas_prod,
    filas_cli,
    error=None
):
    db["etl_logs"].insert_one({
        "fecha_ejecucion": datetime.now().isoformat(),
        "estado": estado,
        "filas_cargadas": {
            "fact_ventas": filas_fact,
            "dim_producto": filas_prod,
            "dim_cliente": filas_cli
        },
        "detalle_error": error
    })

def obtener_ultima_carga(conn):
    with conn.cursor() as cur:
        cur.execute("""
            SELECT MAX(fecha_ejecucion)
            FROM public.etl_log
            WHERE estado = 'exitoso'
        """)
        r = cur.fetchone()[0]
    return r if r else datetime(2000, 1, 1)

def calcular_sentimiento(texto):
    if not texto:
        return None

    texto = texto.lower()
    positivos = ["excelente", "perfecto", "increíble", "recomiendo", "bueno", "genial"]
    negativos = ["malo", "pésimo", "horrible", "defectuoso", "problema", "falla"]

    score = (
        sum(p in texto for p in positivos)
        -
        sum(n in texto for n in negativos)
    )

    if score > 0:
        return "positivo"
    elif score < 0:
        return "negativo"
    return "neutro"

# ============================================================
# EXTRAER
# ============================================================

def extraer_postgres(conn, desde_fecha):
    print(f"[EXTRACT] Desde fecha de control: {desde_fecha}")
    tablas = {}

    tablas["lineas"] = pd.read_sql("""
        SELECT
            lp.id_linea_pedido,
            lp.id_pedido,
            lp.id_producto,
            lp.cantidad,
            lp.precio_unitario,
            p.id_cliente,
            p.fecha AS fecha_pedido,
            p.id_estado
        FROM public."Linea_pedido" lp
        JOIN public."Pedidos" p
            ON lp.id_pedido = p.id_pedido
        WHERE p.fecha >= %s
    """, conn, params=(desde_fecha,))

    tablas["productos"] = pd.read_sql("""
        SELECT
            pr.id_producto,
            pr.nombre,
            c.nombre_categoria AS categoria,
            m.nombre_marca AS marca,
            pr.precio AS precio_actual,
            pr.descripcion AS especificacion_resumen
        FROM public."Productos" pr
        JOIN public."Categorias" c ON pr.id_categoria = c.id_categoria
        JOIN public."Marca" m ON pr.id_marca = m.id_marca
    """, conn)

    tablas["clientes"] = pd.read_sql("""
        SELECT id_cliente, nombre, dni, email, direccion FROM public."Clientes"
    """, conn)

    tablas["facturas"] = pd.read_sql("""
        SELECT id_factura, id_pedido FROM public."Facturas"
    """, conn)

    tablas["pagos"] = pd.read_sql("""
        SELECT id_factura, id_medio_pago FROM public."Pagos"
    """, conn)

    tablas["medios_pago"] = pd.read_sql("""
        SELECT id_medio_pago, descripcion FROM public."MediosPago"
    """, conn)

    tablas["entregas"] = pd.read_sql("""
        SELECT id_pedido, id_transportista, fecha_estimada, fecha_entrega FROM public."Entregas"
    """, conn)

    tablas["transportistas"] = pd.read_sql("""
        SELECT id_transportista, nombre, contacto FROM public."Transportistas"
    """, conn)

    tablas["reclamos"] = pd.read_sql("""
        SELECT id_reclamo, id_pedido FROM public."Reclamos"
    """, conn)

    tablas["resenias"] = pd.read_sql("""
        SELECT id_resenia, id_producto, id_cliente, puntuacion FROM public."Resenias"
    """, conn)

    return tablas

# ============================================================
# MONGO
# ============================================================

def extraer_mongo(db, ids_resenias, ids_reclamos):
    resenias = {}
    for d in db["resenias_comentarios"].find({
        "id_resenia": {"$in": ids_resenias}
    }):
        resenias[d["id_resenia"]] = {
            "comentario": d.get("comentario", ""),
            "sentimiento": d.get("sentimiento", "neutral")
        }

    reclamos = {}
    for d in db["reclamos_detalle"].find({
        "id_reclamo": {"$in": ids_reclamos}
    }):
        reclamos[d["id_reclamo"]] = len(d.get("historial", []))

    specs = {}
    for d in db["especificaciones_productos"].find():
        specs[d["id_producto"]] = d.get("especificaciones", {})

    return resenias, reclamos, specs

# ============================================================
# TRANSFORMACION
# ============================================================

def transformar(tablas, resenias_mongo, reclamos_mongo, specs_mongo):
    fact = tablas["lineas"].copy()

    fact["monto_total"] = fact["cantidad"] * fact["precio_unitario"]
    fact["fecha_pedido"] = pd.to_datetime(fact["fecha_pedido"]).dt.normalize()

    df_facturas = tablas["facturas"].drop_duplicates(subset=["id_pedido"])
    fact = fact.merge(df_facturas, on="id_pedido", how="left")

    df_pagos = tablas["pagos"].drop_duplicates(subset=["id_factura"])
    fact = fact.merge(df_pagos, on="id_factura", how="left")

    df_entregas = tablas["entregas"].drop_duplicates(subset=["id_pedido"])
    fact = fact.merge(df_entregas, on="id_pedido", how="left")

    df_reclamos_clean = tablas["reclamos"].copy()
    
    # Mapeamos la cantidad de estados de Mongo antes de agrupar por pedido
    df_reclamos_clean["cant_estados_reclamo"] = df_reclamos_clean["id_reclamo"].map(
        lambda x: reclamos_mongo.get(x, 0) if pd.notnull(x) else 0
    )
    
    # Agrupamos por pedido quedándonos con el id_reclamo máximo y sumando estados
    df_reclamos_agrupado = df_reclamos_clean.groupby("id_pedido").agg({
        "id_reclamo": "first",
        "cant_estados_reclamo": "sum"
    }).reset_index()
    
    fact = fact.merge(df_reclamos_agrupado, on="id_pedido", how="left")

    fact["tiene_reclamo"] = fact["id_reclamo"].notnull()
    fact["cant_estados_reclamo"] = fact["cant_estados_reclamo"].fillna(0).astype(int)

    puntuaciones = tablas["resenias"].groupby("id_producto")["puntuacion"].mean().reset_index()
    fact = fact.merge(puntuaciones, on="id_producto", how="left")
    fact.rename(columns={"puntuacion": "puntuacion_resenia"}, inplace=True)

    sentimientos_producto = {}
    for _, r in tablas["resenias"].iterrows():
        id_producto = r["id_producto"]
        id_resenia = r["id_resenia"]
        if id_resenia in resenias_mongo:
            sentimientos_producto[id_producto] = resenias_mongo[id_resenia].get("sentimiento", "neutral")

    fact["sentimiento_resenia"] = fact["id_producto"].map(
        lambda x: sentimientos_producto.get(x, "neutral")
    )

    fact["fecha_entrega"] = pd.to_datetime(fact["fecha_entrega"])
    fact["dias_demora_entrega"] = (fact["fecha_entrega"] - fact["fecha_pedido"]).dt.days
    fact["dias_demora_entrega"] = fact["dias_demora_entrega"].fillna(0).astype(int)

    fact["id_medio_pago"] = fact["id_medio_pago"].fillna(1).astype(int)
    fact["id_transportista"] = fact["id_transportista"].fillna(1).astype(int)

    dim_tiempo = pd.DataFrame()
    dim_tiempo["fecha"] = fact["fecha_pedido"].drop_duplicates().sort_values().reset_index(drop=True)
    dim_tiempo["anio"] = dim_tiempo["fecha"].dt.year
    dim_tiempo["trimestre"] = dim_tiempo["fecha"].dt.quarter
    dim_tiempo["mes"] = dim_tiempo["fecha"].dt.month
    dim_tiempo["nombre_mes"] = dim_tiempo["fecha"].dt.month_name()
    dim_tiempo["semana"] = dim_tiempo["fecha"].dt.isocalendar().week.astype(int)
    dim_tiempo["dia"] = dim_tiempo["fecha"].dt.day
    dim_tiempo["nombre_dia"] = dim_tiempo["fecha"].dt.day_name()
    dim_tiempo["es_fin_semana"] = dim_tiempo["fecha"].dt.weekday >= 5

    df_productos = tablas["productos"].copy()
    def formatear_especificaciones(row):
        id_prod = row["id_producto"]
        specs = specs_mongo.get(id_prod, {})
        if specs:
            return " | ".join(f"{k}: {v}" for k, v in specs.items())
        return row["especificacion_resumen"]

    df_productos["especificacion_resumen"] = df_productos.apply(formatear_especificaciones, axis=1)

    return {
        "fact_ventas": fact,
        "dim_producto": df_productos,
        "dim_cliente": tablas["clientes"],
        "dim_tiempo": dim_tiempo,
        "dim_medio_pago": tablas["medios_pago"],
        "dim_transportista": tablas["transportistas"]
    }

# ============================================================
# DIMENSIONES
# ============================================================

def cargar_dimension(conn, tabla, df, id_col, cols):
    if df.empty:
        return 0

    df = df.copy()
    for c in cols:
        df[c] = df[c].apply(
            lambda x: int(x) if (pd.notnull(x) and hasattr(x, "item") and "int" in str(type(x)).lower())
            else float(x) if (pd.notnull(x) and hasattr(x, "item") and "float" in str(type(x)).lower())
            else x
        )

    filas = [tuple(x) for x in df[cols].itertuples(index=False)]
    placeholders = ", ".join(["%s"] * len(cols))
    cols_sql = ", ".join(cols)

    with conn.cursor() as cur:
        for f in filas:
            cur.execute(f"""
                INSERT INTO {tabla} ({cols_sql})
                VALUES ({placeholders})
                ON CONFLICT ({id_col})
                DO UPDATE SET {', '.join([f"{c} = EXCLUDED.{c}" for c in cols if c != id_col])}
            """, f)
    conn.commit()
    return len(filas)

# ============================================================
# FACT VENTAS
# ============================================================

def cargar_fact_ventas(conn, fact):
    filas = 0
    with conn.cursor() as cur:
        for _, r in fact.iterrows():
            cur.execute("""
                INSERT INTO public.fact_ventas
                (
                    id_tiempo, id_producto, id_cliente, id_medio_pago,
                    id_transportista, cantidad, precio_unitario, monto_total,
                    tiene_reclamo, dias_demora_entrega, puntuacion_resenia,
                    sentimiento_resenia, cant_estados_reclamo
                )
                VALUES
                (
                    %s,%s,%s,%s,%s,
                    %s,%s,%s,%s,%s,
                    %s,%s,%s
                )
            """, (
                int(r["id_tiempo"]),
                int(r["id_producto"]),
                int(r["id_cliente"]),
                int(r["id_medio_pago"]),
                int(r["id_transportista"]),
                int(r["cantidad"]),
                float(r["precio_unitario"]),
                float(r["monto_total"]),
                bool(r["tiene_reclamo"]),
                int(r["dias_demora_entrega"]),
                int(r["puntuacion_resenia"]) if pd.notnull(r["puntuacion_resenia"]) else None,
                r["sentimiento_resenia"],
                int(r["cant_estados_reclamo"])
            ))
            filas += 1
    conn.commit()
    return filas

# ============================================================
# EJECUTAR ETL
# ============================================================

def ejecutar_etl():
    print("=" * 50)
    conn_oltp = conectar_postgres(PG_OLTP_URL)
    conn_dwh = conectar_postgres(PG_DWH_URL)
    db = conectar_mongo()

    try:
        desde = obtener_ultima_carga(conn_dwh)
        tablas = extraer_postgres(conn_oltp, desde)

        ids_r = tablas["resenias"]["id_resenia"].tolist()
        ids_re = tablas["reclamos"]["id_reclamo"].tolist()

        res_mongo, rec_mongo, specs_mongo = extraer_mongo(db, ids_r, ids_re)

        datos = transformar(tablas, res_mongo, rec_mongo, specs_mongo)

        cargar_dimension(conn_dwh, "public.dim_cliente", datos["dim_cliente"], "id_cliente", 
                         ["id_cliente", "nombre", "dni", "email", "direccion"])

        cargar_dimension(conn_dwh, "public.dim_producto", datos["dim_producto"], "id_producto", 
                         ["id_producto", "nombre", "categoria", "marca", "precio_actual", "especificacion_resumen"])

        cargar_dimension(conn_dwh, "public.dim_medio_pago", datos["dim_medio_pago"], "id_medio_pago", 
                         ["id_medio_pago", "descripcion"])

        cargar_dimension(conn_dwh, "public.dim_transportista", datos["dim_transportista"], "id_transportista", 
                         ["id_transportista", "nombre", "contacto"])

        cargar_dimension(conn_dwh, "public.dim_tiempo", datos["dim_tiempo"], "fecha", 
                         ["fecha", "anio", "trimestre", "mes", "nombre_mes", "semana", "dia", "nombre_dia", "es_fin_semana"])

        dim_t = pd.read_sql("SELECT id_tiempo, fecha FROM public.dim_tiempo", conn_dwh)
        dim_t["fecha"] = pd.to_datetime(dim_t["fecha"]).dt.normalize()

        datos["fact_ventas"] = datos["fact_ventas"].merge(
            dim_t, left_on="fecha_pedido", right_on="fecha", how="left"
        )

        filas_fact = cargar_fact_ventas(conn_dwh, datos["fact_ventas"])

        registrar_log_postgres(conn_dwh, "exitoso", filas_fact, len(datos["dim_producto"]), len(datos["dim_cliente"]))
        registrar_log_mongo(db, "exitoso", filas_fact, len(datos["dim_producto"]), len(datos["dim_cliente"]))

        print("\nETL OK")

    except Exception as e:
        conn_dwh.rollback()
        print("\nERROR EN ETL\n")
        print(traceback.format_exc())
        registrar_log_postgres(conn_dwh, "fallido", 0, 0, 0, str(e))

    finally:
        conn_oltp.close()
        conn_dwh.close()

if __name__ == "__main__":
    ejecutar_etl()