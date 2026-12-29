"""Barrido amplio: busca lo más visto del mes sin partir de la lista de nichos, para no perderse ganadores.

python3 -m radar.barrido            -> datos/barrido.json (una petición por búsqueda, 100 vídeos cada una)
python3 -m radar.barrido suscriptores -> vuelve a pedir los vídeos con suscriptores dudosos
python3 -m radar.barrido detalles F -> pide suscriptores, fotogramas y retención de los ids del archivo F
"""
import datetime as dt
import re
import sys
import urllib.parse

from radar.comun import guardar, leer, ruta
from radar.recoger_local import Bloqueo, ficha, pedir

MES_POR_VISITAS = "CAMSBAgEEAE"     # orden por visitas, subidos este mes, solo vídeos
P = ruta("datos", "bruto_barrido.json")
P_DET = ruta("datos", "bruto_detalles.json")


def buscar_todo():
    hoy = dt.date.today().isoformat()
    datos = leer(P, {})
    if not datos.get("fecha") or (dt.date.today() - dt.date.fromisoformat(datos["fecha"])).days > 1:
        datos = {"fecha": hoy, "hechas": [], "videos": {}}
    config = leer(ruta("config", "barrido.json"))
    for es, en in zip(config["es"], config["en"]):
        for idioma, frase in (("es", es), ("en", en)):
            clave = idioma + "|" + frase
            if clave in datos["hechas"]:
                continue
            r = pedir(idioma, "--flat-playlist", "-I", "1:100", "-J", "https://www.youtube.com/results?search_query=%s&sp=%s"
                      % (urllib.parse.quote_plus(frase), MES_POR_VISITAS)) or {}
            nuevos = 0
            for e in r.get("entries") or []:
                vid = str(e.get("id"))
                if not re.fullmatch(r"[\w-]{11}", vid) or (e.get("duration") or 0) <= 180 or e.get("live_status"):
                    continue
                v = datos["videos"].setdefault(vid, {
                    "id": vid, "titulo": str(e.get("title"))[:140], "canal": str(e.get("channel"))[:60], "canal_id": e.get("channel_id"),
                    "visitas": e.get("view_count") or 0, "duracion": e.get("duration"), "busquedas": []})
                nuevos += not v["busquedas"]
                v["busquedas"].append(clave)
            datos["hechas"].append(clave)
            guardar(P, datos)
            print("%s: %d nuevos, %d en total" % (clave, nuevos, len(datos["videos"])), flush=True)


def suscriptores_dudosos():
    """Vídeos largos cuya cifra de suscriptores puede estar cortada y hay que volver a pedir."""
    from radar.puntuar import subs_fiables
    categorias = leer(ruta("datos", "categorias.json"), {})
    return list(dict.fromkeys(v["id"] for v in leer(ruta("datos", "bruto.json"), []) if v["type"] == "video" and v.get("numberOfSubscribers")
                              and subs_fiables(v) is None and categorias.get(v["id"]) not in ("fuera", "dudoso")))


def pedir_detalles(ids):
    detalles = leer(P_DET, {})
    fallos = 0
    for n, vid in enumerate(ids, 1):
        if vid in detalles or not re.fullmatch(r"[\w-]{11}", vid):
            continue
        d = pedir("es", "-j", "https://www.youtube.com/watch?v=" + vid)
        fallos = 0 if d else fallos + 1
        if fallos >= 8:
            raise Bloqueo("8 vídeos seguidos sin respuesta")
        if d:
            detalles[vid] = ficha(d, "detalle")
            guardar(P_DET, detalles)
        if n % 25 == 0:
            print("%d de %d" % (n, len(ids)), flush=True)


def main():
    try:
        if sys.argv[1:2] == ["detalles"]:
            pedir_detalles([x.strip() for x in open(sys.argv[2], encoding="utf-8") if x.strip()])
        elif sys.argv[1:2] == ["suscriptores"]:
            pedir_detalles(suscriptores_dudosos())
        else:
            buscar_todo()
    except Bloqueo as e:
        print("PARADA: YouTube pide ir más despacio (%s)." % e, flush=True)
        raise SystemExit(2)
    print("TERMINADO", flush=True)


if __name__ == "__main__":
    main()
