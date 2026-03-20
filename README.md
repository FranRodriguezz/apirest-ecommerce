# API REST - Plataforma de eCommerce

## Tabla de Contenidos
- [API REST - Plataforma de eCommerce](#api-rest---plataforma-de-ecommerce)
  - [Tabla de Contenidos](#tabla-de-contenidos)
  - [Introducción](#introducción)
  - [Desafíos del Proyecto](#desafíos-del-proyecto)
  - [Pre-requisitos](#pre-requisitos)
  - [Ejecución con Docker (Recomendado)](#ejecución-con-docker-recomendado)
  - [Testing y Desarrollo Local](#testing-y-desarrollo-local)

## Introducción
Este proyecto es un servicio backend desarrollado con FastAPI y Python que gestiona el catálogo de productos y el carrito de compras de una plataforma de eCommerce. Utiliza PostgreSQL como motor de base de datos relacional mediante SQLAlchemy, implementando buenas prácticas como el manejo estandarizado de errores (RFC 7807), logging, y despliegue en contenedores.

## Desafíos del Proyecto
El mayor desafío del proyecto fue garantizar la integridad de los datos y el manejo del estado durante la eliminación de productos. Fue necesario implementar cuidadosamente el borrado en cascada, asegurando que cuando se elimina un producto del catálogo, los ítems correspondientes se eliminen automáticamente de los carritos de todos los usuarios afectados y los precios totales se recalcularan de forma precisa, mitigando problemas de caché del ORM en memoria.

## Pre-requisitos
El proyecto está diseñado para ejecutarse en contenedores, por lo que el único requisito estricto para levantar la aplicación es tener instalado el motor de contenedores.
* **Para ejecución del servicio:** Docker y Docker Compose.
* **Para desarrollo y testing local (opcional):** Python 3.10+ y `pip`.

## Ejecución con Docker (Recomendado)
La aplicación y su base de datos (PostgreSQL 17.9) están orquestadas mediante Docker Compose, facilitando su despliegue en cualquier máquina sin necesidad de instalar Python ni dependencias locales.

Comando para construir la imagen, inicializar la base de datos y levantar el servicio en segundo plano:

```bash
# En Windows (Docker Desktop debe estar inicializado previamente):
docker compose up --build -d

# En Linux/WSL:
sudo docker compose up --build -d
```

*(Nota: La primera vez que se levanta el entorno, PostgreSQL puede tardar unos segundos en inicializarse por completo. La API quedará escuchando en http://localhost:8080 y la documentación interactiva en http://localhost:8080/docs).*

Comandos útiles adicionales:
* Ver los logs en vivo:
```bash
# En Windows:
docker compose logs -f

# En Linux/WSL:
sudo docker compose logs -f
```
* Detener y eliminar los contenedores de forma segura:
```bash
# En Windows:
docker compose down

# En Linux/WSL:
sudo docker compose down
```

## Testing y Desarrollo Local
El proyecto cuenta con una suite de pruebas automatizadas End-to-End (E2E) que validan el correcto funcionamiento y las reglas de negocio de cada endpoint. Para esto se utilizó la librería **pytest**.

* [Guía de usuario de pytest (Documentación Oficial)](https://docs.pytest.org/en/latest/how-to/index.html)

Para aislar la ejecución de las pruebas, se recomienda crear un entorno virtual. En la raíz del proyecto, ejecutar los siguientes comandos:

1. Crear y activar el entorno virtual:
```bash
python -m venv venv
source venv/bin/activate  # En Linux
# o en Windows: .\venv\Scripts\activate (sin source)
```

2. Instalar las dependencias requeridas:
```bash
pip install -r requirements.txt
pip install pytest httpx
```

3. Ejecutar la suite de pruebas:
```bash
pytest
```