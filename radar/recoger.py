"""Pide a Apify los vídeos recientes de cada nicho.

La clave se lee de la variable APIFY_TOKEN y nunca se escribe en pantalla.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from radar.comun import leer, lista_nichos, ruta, guardar

API = "https://api.apify.com/v2"
ACTOR = "streamers~youtube-scraper"
ESPERA_MAXIMA = 3600


def llamar(token, metodo, camino, cuerpo=None, intentos=1):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    for n in range(intentos):
        peticion = urllib.request.Request(API + camino, data=datos, method=metodo, headers={
            "Authorization": "Bearer " + token, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(peticion, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise SystemExit("Apify ha rechazado la petición (código %d). 401 = clave incorrecta; "
                                 "402/403 = crédito o permisos." % e.code)
            error = e
        except (urllib.error.URLError, TimeoutError) as e:
            error = e
        if n + 1 < intentos:
            time.sleep(5 * (n + 1))
    raise SystemExit("No se ha podido hablar con Apify: %s" % error)


def recoger(token, busquedas, config, tope):
    entrada = {
        "searchQueries": busquedas,
        "maxResults": config["videos_largos_por_busqueda"],
        "maxResultsShorts": config["shorts_por_busqueda"],
        "maxResultStreams": 0,
        "dateFilter": "month",
        "sortingOrder": "relevance",
    }
    filtro = urllib.parse.urlencode({"maxTotalChargeUsd": tope, "timeout": ESPERA_MAXIMA})
    # Sin reintentos: repetir el arranque podría cobrar dos veces.
    ejec = llamar(token, "POST", "/acts/%s/runs?%s" % (ACTOR, filtro), entrada)["data"]
    print("Escaneo iniciado. Tope de gasto: %.2f $" % tope)
    limite = time.time() + ESPERA_MAXIMA + 120
    while ejec["status"] in ("READY", "RUNNING", "TIMING-OUT", "ABORTING"):
        if time.time() > limite:
            raise SystemExit("El escaneo tarda demasiado; se cancela.")
        time.sleep(15)
        ejec = llamar(token, "GET", "/actor-runs/" + ejec["id"], intentos=5)["data"]
    print("Estado: %s · Gasto: %s $" % (ejec["status"], ejec.get("usageTotalUsd", "?")))
    if ejec["status"] != "SUCCEEDED":
        raise SystemExit("Apify no ha terminado bien. Se conserva el último informe.")
    videos, salto = [], 0
    while True:
        lote = llamar(token, "GET", "/datasets/%s/items?clean=true&limit=1000&offset=%d"
                      % (ejec["defaultDatasetId"], salto), intentos=5)
        videos += lote
        if len(lote) < 1000:
            return videos
        salto += 1000


def main():
    prueba = "--prueba" in sys.argv
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        raise SystemExit("Falta la clave APIFY_TOKEN_RADAR en los Secrets de GitHub.")
    config = leer(ruta("config", "nichos.json"))
    nichos = lista_nichos(config, leer(ruta("datos", "exploracion.json")), prueba)
    busquedas = sorted({n[i] for n in nichos for i in ("es", "en") if n.get(i)})
    videos = recoger(token, busquedas, config, 0.5 if prueba else config["tope_gasto_usd"])
    guardar(ruta("datos", "bruto.json"), videos)
    print("%d búsquedas, %d vídeos recibidos" % (len(busquedas), len(videos)))


if __name__ == "__main__":
    main()
