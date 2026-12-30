"""Recoge vídeos con yt-dlp, aislado y con pausas. No descarga vídeos ni usa cuentas.

Uso: python3 -m radar.recoger_local --maximo 300 --largos 5 --shorts 4
Se puede repetir el mismo día con números mayores: sigue donde lo dejó.
"""
import argparse
import datetime as dt
import json
import os
import random
import re
import subprocess
import time
import urllib.parse

from radar.comun import guardar, leer, lista_nichos, ruta

YTDLP = os.path.expanduser("~/.local/share/radar-ytdlp/ytdlp.sh")
PAUSA = (5, 9)           # segundos entre peticiones: unos 300 vídeos por hora, el límite orientativo
SENAL_BLOQUEO = re.compile(r"not a bot|HTTP Error 429|Too Many Requests|rate.?limit", re.I)


class Bloqueo(Exception):
    pass


def bloqueado(texto):
    return bool(SENAL_BLOQUEO.search(texto))


def pasada_la_hora(limite, ahora=None):
    """RADAR_HASTA="2026-12-30T05:28": a partir de ahí no sale ninguna petición más."""
    return bool(limite) and (ahora or dt.datetime.now()) >= dt.datetime.fromisoformat(limite)


def pedir(idioma, *argumentos):
    if pasada_la_hora(os.environ.get("RADAR_HASTA")):
        print("HORA LÍMITE: no se piden más datos. Lo recibido está guardado.", flush=True)
        raise SystemExit(4)
    r = subprocess.run([YTDLP, "--extractor-args", "youtube:lang=" + idioma, *argumentos],
                       capture_output=True, text=True, timeout=120)
    time.sleep(random.uniform(*PAUSA))
    if bloqueado(r.stderr):
        raise Bloqueo(r.stderr.strip().splitlines()[-1][:200])
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def buscar(nicho, idioma, formato, minimas, otra=False):
    if formato == "largo":
        # EgQIBBAB = subidos este mes, solo vídeos
        url = "https://www.youtube.com/results?search_query=%s&sp=EgQIBBAB" % urllib.parse.quote_plus(
            nicho[("otra_" if otra else "") + idioma])
    else:
        url = "https://www.youtube.com/hashtag/%s/shorts" % urllib.parse.quote(nicho["etiqueta_" + idioma])
    datos = pedir(idioma, "--flat-playlist", "-I", "1:30", "-J", url) or {}
    ids = []
    for e in datos.get("entries") or []:
        if not re.fullmatch(r"[\w-]{11}", str(e.get("id"))):
            continue
        if formato == "largo" and ((e.get("duration") or 0) <= 180 or (e.get("view_count") or 0) < minimas):
            continue
        ids.append(e["id"])
    return ids


def turnos(listas, cuantos):
    """Un vídeo de cada búsqueda por ronda: si hay que parar, todos los nichos quedan igual."""
    for ronda in range(max(cuantos.values())):
        for clave, ids in listas.items():
            if ronda < cuantos[clave[-1]] and ronda < len(ids):
                yield (ids[ronda],) + clave


def tira(d):
    """Fotogramas repartidos por todo el vídeo (láminas de 5x5): dirección, cuántas láminas y segundos entre fotogramas."""
    for f in d.get("formats") or []:
        if f.get("format_id") == "sb1" and f.get("fragments") and f.get("fps"):
            url = f["fragments"][0].get("url") or ""
            if url.startswith("https://i.ytimg.com/sb/"):
                return {"url": url, "laminas": len(f["fragments"]), "paso": round(1 / f["fps"], 2)}
    return None


def ficha(d, busqueda):
    ts = d.get("timestamp")
    fecha = dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat() if ts else None
    vivo = d.get("live_status") in ("is_live", "is_upcoming", "was_live", "post_live")
    # Con dos o más canales firmando, yt-dlp corta la cifra de suscriptores (4,56 M se queda en 456): no se usa.
    firmas = max(1, len(d.get("creators") or []))
    return {"firmas": firmas, "id": d.get("id"), "title": d.get("title"), "viewCount": d.get("view_count"), "date": fecha,
            "type": "stream" if vivo else "shorts" if d.get("media_type") == "short" else "video",
            "input": busqueda, "numberOfSubscribers": d.get("channel_follower_count") if firmas == 1 else None,
            "channelName": d.get("channel"), "duration": d.get("duration"), "text": (d.get("description") or "")[:1500],
            "hashtags": (d.get("tags") or [])[:40],
            # Pistas para clasificar: llegan en la misma respuesta, sin pedir nada más.
            "categoria_yt": (d.get("categories") or [None])[0], "idioma_audio": d.get("language"),
            "capitulos": [str(c.get("title"))[:60] for c in (d.get("chapters") or [])[:8]],
            "me_gusta": d.get("like_count"), "comentarios": d.get("comment_count"), "tira": tira(d),
            # Gráfico público de "lo más repetido": 100 valores de 0 a 1. Solo lo tienen los vídeos con bastantes visitas.
            "repetido": [round(h.get("value") or 0, 2) for h in d.get("heatmap") or []]}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--maximo", type=int, default=300)
    a.add_argument("--largos", type=int, default=5)
    a.add_argument("--shorts", type=int, default=4)
    a.add_argument("--continuar", action="store_true", help="suma a los datos de ayer si se pasa de medianoche")
    a.add_argument("--exploracion", action="store_true", help="incluye los temas de exploración (vídeo largo)")
    a.add_argument("--otro-angulo", action="store_true", help="hace la segunda búsqueda de cada nicho y empieza por ella")
    a.add_argument("--solo", help="ids de nicho separados por comas: escanea solo esos y conserva lo demás")
    a = a.parse_args()
    config = leer(ruta("config", "nichos.json"))
    if a.solo:
        pedidos = set(a.solo.split(","))
        config["nichos"] = [n for n in config["nichos"] if n["id"] in pedidos]
        if len(config["nichos"]) != len(pedidos) or not a.continuar:
            raise SystemExit("--solo necesita ids que existan y --continuar, para no borrar lo ya recogido")
    hoy = dt.date.today().isoformat()
    p_cola, p_bruto = ruta("datos", "bruto_cola.json"), ruta("datos", "bruto.json")
    cola = leer(p_cola, {})
    if cola.get("fecha") != hoy and not (a.continuar and cola):
        cola = {"fecha": hoy, "listas": {}, "vistos": []}
        guardar(p_bruto, [])
    bruto = leer(p_bruto, [])
    todos = lista_nichos(config, leer(ruta("datos", "exploracion.json"), {})) if a.exploracion else config["nichos"]
    fallos = nuevos = 0
    try:
        for formato in ("largo", "short"):
            for n in todos:
                for idioma in ("es", "en"):
                    if not n.get(idioma if formato == "largo" else "etiqueta_" + idioma):
                        continue
                    clave = "|".join((n["id"], idioma, formato))
                    if clave not in cola["listas"]:
                        cola["listas"][clave] = buscar(n, idioma, formato, config["visitas_minimas"])
                        guardar(p_cola, cola)
                        print("búsqueda %s: %d" % (clave, len(cola["listas"][clave])), flush=True)
        # Segunda búsqueda para los nichos con pocos vídeos largos.
        for n in config["nichos"]:
            for idioma in ("es", "en"):
                clave = "|".join((n["id"], idioma, "largo"))
                lista = cola["listas"][clave]
                if len(lista) < a.largos and n.get("otra_" + idioma) and clave not in cola.setdefault("ampliadas", []) + cola.get("angulos", []):
                    lista += [v for v in buscar(n, idioma, "largo", config["visitas_minimas"], True) if v not in lista]
                    cola["ampliadas"].append(clave)
                    guardar(p_cola, cola)
                    print("ampliada %s: %d" % (clave, len(lista)), flush=True)
        # Búsqueda desde otro ángulo: sus resultados pasan delante de los ya conocidos.
        for n in config["nichos"] if a.otro_angulo else []:
            for idioma in ("es", "en"):
                clave = "|".join((n["id"], idioma, "largo"))
                if n.get("otra_" + idioma) and clave not in cola.setdefault("angulos", []):
                    lista = cola["listas"][clave]
                    nuevos_ids = [v for v in buscar(n, idioma, "largo", config["visitas_minimas"], True) if v not in lista]
                    cola["listas"][clave] = nuevos_ids + lista
                    cola["angulos"].append(clave)
                    guardar(p_cola, cola)
                    print("otro ángulo %s: %d nuevos" % (clave, len(nuevos_ids)), flush=True)
        nichos = {n["id"]: n for n in todos}
        listas = {tuple(k.split("|")): v for k, v in cola["listas"].items() if k.split("|")[0] in nichos}
        for vid, nid, idioma, formato in turnos(listas, {"largo": a.largos, "short": a.shorts}):
            marca = "|".join((vid, nid, idioma))
            if marca in cola["vistos"]:
                continue
            if nuevos >= a.maximo:
                break
            d = pedir(idioma, "-j", "https://www.youtube.com/watch?v=" + vid)
            nuevos += 1
            cola["vistos"].append(marca)
            if d:
                fallos = 0
                bruto.append(ficha(d, nichos[nid][idioma]))
            else:
                fallos += 1
                if fallos >= 8:
                    raise Bloqueo("8 vídeos seguidos sin respuesta")
            guardar(p_bruto, bruto)
            guardar(p_cola, cola)
            if nuevos % 25 == 0:
                print("%d vídeos pedidos, %d recibidos" % (nuevos, len(bruto)), flush=True)
    except Bloqueo as e:
        print("PARADA: YouTube pide ir más despacio (%s). Datos guardados: %d vídeos." % (e, len(bruto)), flush=True)
        raise SystemExit(2)
    print("TERMINADO: %d pedidos ahora, %d recibidos en total" % (nuevos, len(bruto)), flush=True)


if __name__ == "__main__":
    main()
