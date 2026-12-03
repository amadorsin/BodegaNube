import json
import urllib.request

INVENTARIO_URL = "http://98.88.84.249:8082/api/productos"

def lambda_handler(event, context):
    print("=== Evento recibido en BodegaNube Lambda ===")
    registros = event.get("Records", [])

    # 1. Consultar inventario actual desde el cluster Docker Swarm
    total_productos = 0
    try:
        with urllib.request.urlopen(INVENTARIO_URL, timeout=12) as resp:
            productos = json.loads(resp.read().decode("utf-8"))
            total_productos = len(productos)
            print(f"Conexión con ms-inventario OK. Productos registrados: {total_productos}")
    except Exception as e:
        print(f"No se pudo consultar ms-inventario: {e}")

    # 2. Procesar cada mensaje recibido desde la cola SQS
    procesados = []
    for record in registros:
        cuerpo = json.loads(record["body"])
        orden_id = cuerpo.get("ordenId", "SIN-ID")
        sku = cuerpo.get("sku", "SIN-SKU")
        cantidad = cuerpo.get("cantidad", 0)

        print(f"Procesando orden {orden_id} | SKU: {sku} | Cantidad: {cantidad}")
        procesados.append({
            "ordenId": orden_id,
            "sku": sku,
            "cantidad": cantidad,
            "estado": "PROCESADA_EN_PICKING"
        })

    return {
        "statusCode": 200,
        "body": json.dumps({
            "mensaje": "Ordenes procesadas correctamente por Lambda",
            "productosEnInventario": total_productos,
            "ordenes": procesados
        })
    }