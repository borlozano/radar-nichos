"""Piezas compartidas por todo el radar."""
import json
import os
import re
import unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta(*partes):
    return os.path.join(RAIZ, *partes)


def leer(path, defecto=None):
    if not os.path.exists(path):
        return defecto
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def guardar(path, datos):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporal = path + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
    os.replace(temporal, path)


def simplificar(texto):
    """minúsculas y sin acentos"""
    t = unicodedata.normalize("NFKD", str(texto or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def slug(texto):
    return re.sub(r"[^a-z0-9]+", "-", simplificar(texto)).strip("-")


def exploracion_activa(config, estado):
    """Los 4 huecos de exploración: los guardados o, la primera vez, los iniciales."""
    if estado and estado.get("activos"):
        return estado["activos"]
    return [{"id": "exp-" + slug(e["termino"]), "termino": e["termino"],
             "idioma": e["idioma"], "semanas": 0} for e in config["exploracion_inicial"]]


def lista_nichos(config, estado, prueba=False):
    if prueba:
        return [n for n in config["nichos"] if n["id"] in config["nichos_prueba"]]
    nichos = list(config["nichos"])
    for e in exploracion_activa(config, estado):
        nichos.append({"id": e["id"], "nombre": e["termino"].capitalize(), "tema": "Exploración",
                       e["idioma"]: e["termino"], "facilidad_ia": 3, "exploracion": True})
    return nichos
