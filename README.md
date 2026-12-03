# Caso 05: BodegaNube - Arquitectura Cloud, Microservicios y Serverless

Sistema distribuido de gestión logística y control de bodegas basado en **4 microservicios Spring Boot**, contenedorizados con **Docker**, orquestados mediante **Docker Swarm sobre AWS EC2**, automatizados con un pipeline **CI/CD en GitHub Actions** y extendidos con una arquitectura **Serverless en AWS** (Amazon SQS, AWS Lambda, CloudWatch y Amazon API Gateway), persistiendo datos en **Oracle Cloud Autonomous Database (`BDJAVA`)**.

---

## Arquitectura General

```text
                       ┌─────────────────────────────┐
                       │     Amazon API Gateway      │
                       │   (HTTP API - HTTPS único)  │
                       └──────────────┬──────────────┘
                                      │
          ┌───────────────────────────┴───────────────────────────┐
          ▼                                                       ▼
┌────────────────────────────────────────────────────┐  ┌────────────────────────┐
│       Clúster Docker Swarm (AWS EC2 - us-east-1)   │  │   Arquitectura Eventos │
│   ┌──────────────────┐      ┌──────────────────┐   │  │                        │
│   │  swarm-manager   │◄────►│   swarm-worker   │   │  │  Amazon SQS            │
│   │  (t3.medium)     │overlay│  (t3.medium)    │   │  │  (bodeganube-ordenes)  │
│   └────────┬─────────┘      └────────┬─────────┘   │  │           │            │
│            └────────────┬────────────┘             │  │           ▼            │
│   ms-autenticacion (:8081) | ms-inventario (:8082) │  │  AWS Lambda (Py 3.12)  │
│   ms-ordenes       (:8083) | ms-picking    (:8084) │◄─┼── consulta inventario  │
└─────────────────────────┬──────────────────────────┘  │           │            │
                          │ Wallet mTLS (/app/wallet)   │           ▼            │
                          ▼                             │   Amazon CloudWatch    │
             ┌─────────────────────────┐                └────────────────────────┘
             │  Oracle Cloud Database  │
             │  Autonomous DB (BDJAVA) │
             └─────────────────────────┘
```

### Catálogo de Microservicios

| Microservicio | Puerto | Endpoint Base | Imagen en Docker Hub | Responsabilidad |
| :--- | :---: | :--- | :--- | :--- |
| `ms-autenticacion` | `8081` | `/api/usuarios` | `catguat/bodeganube-autenticacion:1.0` | Gestión de usuarios y credenciales |
| `ms-inventario` | `8082` | `/api/productos` | `catguat/bodeganube-inventario:1.0` | Catálogo de productos, categorías y stock |
| `ms-ordenes` | `8083` | `/api/ordenes` | `catguat/bodeganube-ordenes:1.0` | Registro y seguimiento de órdenes |
| `ms-picking` | `8084` | `/api/despachos` | `catguat/bodeganube-picking:1.0` | Preparación y control de despachos |

---

## Estructura del Repositorio

```text
bodegaNube/
├── .github/
│   └── workflows/
│       └── ci-cd.yml               # Pipeline CI/CD en GitHub Actions
├── infra/
│   └── provision-aws.sh            # Script de provisión de SQS y S3 con AWS CLI
├── lambda/
│   └── procesador_ordenes.py       # Función FaaS (Python 3.12) disparada por SQS
├── swarm/
│   ├── init-swarm.sh               # Script de inicialización del clúster Swarm
│   └── deploy-swarm.sh             # Script de despliegue del stack en Swarm
├── ms-autenticacion/               # Microservicio Spring Boot + Dockerfile + .dockerignore
├── ms-inventario/                  # Microservicio Spring Boot + Dockerfile + .dockerignore
├── ms-ordenes/                     # Microservicio Spring Boot + Dockerfile + .dockerignore
├── ms-picking/                     # Microservicio Spring Boot + Dockerfile + .dockerignore
├── docker-compose.yml              # Definición multicontenedor compatible con Swarm
├── .gitignore                      # Excluye .env, wallets y archivos sensibles
└── README.md
```

---

## Requisitos Previos y Seguridad

* **Java 17** (Eclipse Temurin) y ** Apache Maven** instalado.
* **Docker Desktop** (local) y cuenta en **Docker Hub**.
* **Oracle Cloud Autonomous Database (`BDJAVA`)** activa con su **Wallet** descargada y descomprimida.
* Cuenta de **AWS Academy Learner Lab** en región `us-east-1`.

### Variables de Entorno (`.env`)

Las credenciales y rutas externas no se versionan en Git (`.env` está excluido en `.gitignore`). Cada entorno utiliza un archivo `.env` con la siguiente estructura:

```env
DB_USERNAME=ADMIN
DB_PASSWORD=<CONTRASEÑA_ORACLE_DB>
WALLET_PATH=/home/ubuntu/wallet   # En Windows local usar: C:/wallet
```

### Secrets configurados en GitHub Actions

| Secret | Propósito |
| :--- | :--- |
| `DOCKER_USERNAME` / `DOCKER_PASSWORD` | Autenticación y publicación de imágenes en Docker Hub (`catguat`) |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_SESSION_TOKEN` | Credenciales temporales de AWS Academy Learner Lab (`us-east-1`) |
| `EC2_HOST` | Dirección IPv4 pública (Elastic IP) del nodo `swarm-manager` |
| `EC2_SSH_KEY` | Contenido de la llave privada `labsuser.pem` para despliegue vía SSH |

---

## 1. Ejecución Local con Docker Compose

1. Compilar los archivos `.jar` de cada microservicio (ejemplo para `ms-inventario`):
   ```bash
   cd ms-inventario
   ./mvnw clean package -DskipTests
   cd ..
   ```
2. Inicializar el modo Swarm local (requerido por la red `overlay` definida en `docker-compose.yml`):
   ```bash
   docker swarm init
   ```
3. Crear el archivo `.env` en la raíz con `WALLET_PATH=C:/wallet` y levantar los 4 servicios:
   ```bash
   docker compose up -d
   docker ps
   ```
4. Detener los contenedores locales:
   ```bash
   docker compose down
   ```

---

## 2. Orquestación con Docker Swarm en AWS EC2

El clúster corre sobre **2 instancias EC2 `t3.medium`** (Ubuntu Server 24.04 LTS) en `us-east-1`: **`swarm-manager`** (Leader) y **`swarm-worker`** (Worker), conectadas mediante el grupo de seguridad `bodeganube-swarm-sg`:

* **Puertos públicos:** `22/TCP` (SSH), `8081-8084/TCP` (microservicios).
* **Puertos internos VPC (`172.31.0.0/16`):** `2377/TCP`, `7946/TCP`, `7946/UDP` y `4789/UDP` (comunicación y red `overlay` de Swarm).

### Inicialización y Despliegue

1. Copiar la carpeta `wallet` a `/home/ubuntu/wallet` en ambos nodos y `docker-compose.yml` al nodo Manager.
2. En `swarm-manager`, inicializar el clúster usando el script incluido y unir al Worker con el token generado:
   ```bash
   bash swarm/init-swarm.sh <IP_PRIVADA_MANAGER>
   docker node ls
   ```
3. Desplegar el stack completo (`bodeganube`):
   ```bash
   bash swarm/deploy-swarm.sh
   docker stack ps bodeganube
   ```

### Escalado Dinámico de Réplicas

Swarm permite escalar servicios en caliente sin interrupción y balancear automáticamente el tráfico entre el Manager y el Worker:

```bash
# Escalar ms-inventario a 2 réplicas distribuidas en el clúster
docker service scale bodeganube_ms-inventario=2
docker service ps bodeganube_ms-inventario

# Reducir nuevamente a 1 réplica
docker service scale bodeganube_ms-inventario=1
```

---

## 3. Pipeline CI/CD y Provisión Cloud (GitHub Actions)

Cada `push` a la rama `main` (o ejecución manual vía `workflow_dispatch`) dispara `.github/workflows/ci-cd.yml` con 4 etapas secuenciales:

1. **`build-and-test`:** Compila los 4 microservicios con Java 17, ejecuta las pruebas unitarias (`mvn clean test package`) y empaqueta los `.jar`.
2. **`provision-cloud`:** Autentica en AWS (`us-east-1`) y ejecuta `infra/provision-aws.sh` para aprovisionar automáticamente la cola **Amazon SQS** (`bodeganube-ordenes-cola`) y el bucket **Amazon S3** (`bodeganube-respaldos-<ACCOUNT_ID>`).
3. **`docker-build-push`:** Construye las 4 imágenes basadas en `eclipse-temurin:17-jre-alpine` y las publica en Docker Hub (`catguat/bodeganube-*:1.0`).
4. **`deploy-swarm`:** Copia el `docker-compose.yml` al nodo `swarm-manager` vía SCP/SSH y ejecuta `docker stack deploy --resolve-image always` para actualizar los servicios en producción sin intervención manual.

---

## 4. Arquitectura Serverless (SQS + Lambda + API Gateway)

### Procesamiento Asíncrono por Eventos (FaaS)

* **Cola de mensajes:** Amazon SQS estándar `bodeganube-ordenes-cola`.
* **Función Lambda:** `bodeganube-procesador-ordenes` (Python 3.12, rol `LabRole`, código versionado en `lambda/procesador_ordenes.py`).
* **Flujo:** Al enviar un mensaje JSON a SQS, el disparador invoca automáticamente la función Lambda, que consulta el inventario vigente en `ms-inventario` sobre EC2, procesa la orden y registra la trazabilidad en **Amazon CloudWatch Logs**.

**Payload de prueba en SQS:**
```json
{
  "ordenId": "ORD-1001",
  "sku": "MON-01",
  "cantidad": 2
}
```

### Puerta de Entrada Única (Amazon API Gateway)

La API HTTP **`bodeganube-gateway`** (etapa `$default`) centraliza el acceso a los 4 microservicios bajo HTTPS, ocultando la IP y los puertos internos de las instancias EC2:

| Método y Ruta | Destino en Docker Swarm |
| :--- | :--- |
| `ANY /api/usuarios` | `http://<IP_PUBLICA_MANAGER>:8081/api/usuarios` |
| `ANY /api/productos` | `http://<IP_PUBLICA_MANAGER>:8082/api/productos` |
| `ANY /api/ordenes` | `http://<IP_PUBLICA_MANAGER>:8083/api/ordenes` |
| `ANY /api/despachos` | `http://<IP_PUBLICA_MANAGER>:8084/api/despachos` |

---

## 5. Validación de Endpoints

Todas las rutas pueden validarse desde **Postman** o `curl` usando la URL unificada de API Gateway:

```bash
curl https://<URL_API_GATEWAY>/api/usuarios
curl https://<URL_API_GATEWAY>/api/productos
curl https://<URL_API_GATEWAY>/api/ordenes
curl https://<URL_API_GATEWAY>/api/despachos
```

Respuesta esperada (`200 OK` en `ms-inventario`):
```json
[
  {
    "id": 1,
    "nombre": "Monitor Gamer",
    "sku": "MON-01",
    "stock": 15,
    "categoria": {
      "id": 1,
      "nombre": "Electronica"
    }
  }
]
```
