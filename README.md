## Integrantes
- Pablo Senn
- Cristian Liempi
- Stefan Lazo

## Cómo usarlo

### Crear entorno (recomendado):

python -m venv venv

source venv/bin/activate    # linux/mac

venv\Scripts\activate       # windows


### Instalar dependencias:
En la terminal:

`pip install fastapi uvicorn numpy`

Y luego guardar el código en python como sensors_api.py.

### Ejecutar la API:

Abrir una nueva terminal desde el archivo `sensors_api.py` y colocar el siguiente código:

`uvicorn sensors_api:app --reload --port 8000`


Abre http://127.0.0.1:8000/docs para ver la documentación automática y probar los endpoints.

### Probar endpoints (ejemplos):

**Temperatura** (últimas 10):

curl "http://127.0.0.1:8000/temperatura"


**Humedad:**

curl "http://127.0.0.1:8000/humedad"


**pH** (filtrar por fecha):

curl "http://127.0.0.1:8000/ph?start=2025-08-19T00:00:00Z&end=2025-08-19T23:59:59Z"