"""Muestra equilibrada para comparar estilos: los mismos nichos con los dos estilos, sin mirar las visitas.

python3 -m radar.muestra_estilos    -> datos/bruto_estilos.json
Los resultados se piden por relevancia, no por visitas, y se guardan también los que apenas tienen visitas:
si solo miramos vídeos que funcionan, un estilo que fracasa mucho parecería mejor de lo que es.
"""
import re
import urllib.parse

from radar.comun import guardar, leer, ruta
from radar.recoger_local import Bloqueo, pedir

MES = "EgQIBBAB"
P = ruta("datos", "bruto_estilos.json")
TEMAS = {
    "edad-media": ("edad media", "medieval life"), "imperio-romano": ("imperio romano", "ancient rome"),
    "antiguo-egipto": ("antiguo egipto", "ancient egypt"), "exp-mitologia-griega-historia": ("mitologia griega", "greek mythology"),
    "que-pasaria-si": ("que pasaria si", "what if"), "cuerpo-humano": ("cuerpo humano", "human body"),
    "leyendas-terror": ("leyendas de terror", "horror legends"), "espacio": ("universo espacio", "space universe"),
    "exp-how-ancient-people-lived": ("prehistoria humanos", "prehistoric humans"), "biografias": ("biografia historia", "historical biography"),
    "segunda-guerra-mundial": ("segunda guerra mundial", "world war 2")}
FORMAS = {"dibujo": ("animado explicado", "animated explained"), "realista": ("recreacion cinematografica ia", "cinematic ai recreation")}


def main():
    datos = leer(P, {"hechas": [], "videos": {}})
    try:
        for nicho, temas in TEMAS.items():
            for i, idioma in enumerate(("es", "en")):
                for forma, palabras in FORMAS.items():
                    clave = "|".join((nicho, idioma, forma))
                    if clave in datos["hechas"]:
                        continue
                    r = pedir(idioma, "--flat-playlist", "-I", "1:40", "-J", "https://www.youtube.com/results?search_query=%s&sp=%s"
                              % (urllib.parse.quote_plus(temas[i] + " " + palabras[i]), MES)) or {}
                    for e in r.get("entries") or []:
                        vid = str(e.get("id"))
                        if re.fullmatch(r"[\w-]{11}", vid) and (e.get("duration") or 0) > 180 and not e.get("live_status"):
                            datos["videos"].setdefault(vid, {"id": vid, "title": str(e.get("title"))[:140], "canal": str(e.get("channel"))[:60],
                                                             "visitas": e.get("view_count") or 0, "nicho": nicho, "idioma": idioma, "forma": forma})
                    datos["hechas"].append(clave)
                    guardar(P, datos)
                    print(clave, len(datos["videos"]), flush=True)
    except Bloqueo as e:
        print("PARADA: YouTube pide ir más despacio (%s)." % e, flush=True)
        raise SystemExit(2)
    print("TERMINADO", flush=True)


if __name__ == "__main__":
    main()
