"""Crea _site/ con datos INVENTADOS para revisar el diseño: python3 -m tests.demo"""
import datetime as dt
import os
import random

from radar import puntuar as p
from radar.comun import leer, lista_nichos, ruta
from radar.generar_web import generar

random.seed(4)
ahora = dt.datetime.now(dt.timezone.utc)
config = leer(ruta("config", "nichos.json"))
nichos = lista_nichos(config, {})
bruto, i = [], 0
for n in nichos:
    fuerza = random.uniform(1.5, 4.5)
    for idioma in ("es", "en"):
        for tipo, cuantos in (("video", 15), ("shorts", 10)):
            for _ in range(cuantos if n.get(idioma) else 0):
                i += 1
                bruto.append({"id": "demo%07d" % i, "title": "Ejemplo inventado %d sobre %s" % (i, n["nombre"]),
                              "viewCount": int(10 ** random.gauss(fuerza, .7)) * 5, "type": tipo, "input": n[idioma],
                              "date": (ahora - dt.timedelta(days=random.randint(1, 30))).isoformat(),
                              "numberOfSubscribers": int(10 ** random.uniform(2.5, 6)), "channelName": "Canal %d" % i,
                              "hashtags": ["#aiart"] if random.random() < .2 else []})
videos, _ = p.limpiar(bruto, nichos, ahora, 45)
r = p.puntuar(videos, nichos, config["pesos"], [])
total = {"%s/%s" % (x["id"], x["formato"]): x["total"] for x in r}
informe = {"demo": True, "fecha": ahora.date().isoformat(), "semanas": 1, "videos": len(videos), "pesos": config["pesos"],
           "nichos": r, "exploracion": {"entran": ["tema nuevo"], "salen": ["tema viejo"]},
           "evolucion": [{"fecha": "", "total": {k: (v or 0) - 3 for k, v in total.items()}}, {"fecha": "", "total": total}]}
os.makedirs(ruta("_site"), exist_ok=True)
with open(ruta("web", "index.html"), encoding="utf-8") as f, open(ruta("_site", "index.html"), "w", encoding="utf-8") as s:
    s.write(generar(informe, {}, f.read()))
