# sensors_api.py
from fastapi import FastAPI, HTTPException, Query
from datetime import datetime, timezone
from threading import Thread, Lock
from typing import Optional
import time, json, random, math

app = FastAPI(title="Invernadero - API de sensores")

# variables
modo_demo = True   # False = tiempos reales

intervalo_temp_demo = 5
intervalo_hum_demo  = 10
intervalo_ph_demo   = 20

intervalo_temp_real = 5            # s
intervalo_hum_real  = 2 * 3600     # 2 h
intervalo_ph_real   = 6 * 3600     # 6 h

retencion_temp_real = 24 * 3600
retencion_hum_real  = 24 * 3600
retencion_ph_real   = 3 * 24 * 3600

periodo_dia_real = 24 * 3600
periodo_dia_demo = 60  # 1 min

if modo_demo:
    int_temp = intervalo_temp_demo
    int_hum  = intervalo_hum_demo
    int_ph   = intervalo_ph_demo
    periodo_dia = periodo_dia_demo
    # mantengo proporciones de retención sin adornos
    ret_temp = retencion_temp_real * (int_temp / intervalo_temp_real)
    ret_hum  = retencion_hum_real  * (int_hum  / intervalo_hum_real)
    ret_ph   = retencion_ph_real   * (int_ph   / intervalo_ph_real)
else:
    int_temp = intervalo_temp_real
    int_hum  = intervalo_hum_real
    int_ph   = intervalo_ph_real
    periodo_dia = periodo_dia_real
    ret_temp = retencion_temp_real
    ret_hum  = retencion_hum_real
    ret_ph   = retencion_ph_real


lock = Lock()
registro_temperatura: list[dict] = []
registro_humedad: list[dict] = []
registro_ph: list[dict] = []
archivo_datos = "datos_sensores.json"


def a_iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()

def recortar(registro: list, segundos: float) -> None:
    limite = time.time() - segundos
    while registro and registro[0]["ts"] < limite:
        registro.pop(0)

def guardar() -> None:
    datos = {
        "temperatura": registro_temperatura,
        "humedad": registro_humedad,
        "ph": registro_ph,
    }
    with open(archivo_datos, "w") as f:
        json.dump(datos, f, indent=2)

def leer_iso(s: Optional[str]) -> Optional[float]:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"start/end con formato ISO8601: {e}")

def filtrar(registro: list, inicio: Optional[float], fin: Optional[float]) -> list[dict]:
    out = []
    for e in registro:
        if inicio is not None and e["ts"] < inicio:
            continue
        if fin is not None and e["ts"] > fin:
            continue
        out.append({"timestamp": a_iso(e["ts"]), "value": e["valor"]})
    return out


def medir_temperatura():
    while True:
        t = time.time()
        fase = 2 * math.pi * ((t % periodo_dia) / periodo_dia)
        base = 20 + 5 * math.sin(fase)
        valor = round(base + random.gauss(0, 0.4), 2)
        with lock:
            registro_temperatura.append({"ts": time.time(), "valor": float(valor)})
            recortar(registro_temperatura, ret_temp)
            guardar()
        time.sleep(int_temp)

def medir_humedad():
    while True:
        valor = round(random.uniform(60, 90), 1)
        with lock:
            registro_humedad.append({"ts": time.time(), "valor": float(valor)})
            recortar(registro_humedad, ret_hum)
            guardar()
        time.sleep(int_hum)

def medir_ph():
    while True:
        valor = round(random.uniform(5.5, 7.5), 3)
        with lock:
            registro_ph.append({"ts": time.time(), "valor": float(valor)})
            recortar(registro_ph, ret_ph)
            guardar()
        time.sleep(int_ph)

for fn in (medir_temperatura, medir_humedad, medir_ph):
    Thread(target=fn, daemon=True).start()

# --- Endpoints
@app.get("/")
def raiz():
    return {"msg": "Invernadero API: /temperatura /humedad /ph  | docs: /docs"}

@app.get("/temperatura")
def obtener_temperatura(
    last: int = 10,
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
):
    inicio = leer_iso(start)
    fin = leer_iso(end)
    with lock:
        if not registro_temperatura:
            raise HTTPException(404, "Sin datos de temperatura.")
        datos = filtrar(registro_temperatura, inicio, fin)
    return {"ultima": (datos[-1] if datos else None), "ultimas_n": (datos[-last:] if datos else [])}

@app.get("/humedad")
def obtener_humedad(start: Optional[str] = Query(None), end: Optional[str] = Query(None)):
    inicio = leer_iso(start)
    fin = leer_iso(end)
    with lock:
        if not registro_humedad:
            raise HTTPException(404, "Sin datos de humedad.")
        datos = filtrar(registro_humedad, inicio, fin)
    return {"ultima": (datos[-1] if datos else None), "historial": datos}

@app.get("/ph")
def obtener_ph(start: Optional[str] = Query(None), end: Optional[str] = Query(None)):
    inicio = leer_iso(start)
    fin = leer_iso(end)
    with lock:
        datos = filtrar(registro_ph, inicio, fin)
    return {"historial": datos}