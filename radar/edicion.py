"""Mide el montaje con los fotogramas repartidos por el vídeo. Lo calcula el Mac: no gasta tokens.

Compara cada fotograma con el siguiente (uno cada 2-10 s). No ve los cortes entre medias,
así que sirve para comparar vídeos entre sí, no para contar cortes exactos.
"""
import os
import re
import struct
import subprocess
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UMBRAL = 22          # diferencia media de color (0-255) a partir de la cual la imagen es otra
MAX_LAMINAS = 4      # repartidas por el vídeo


def bajar(url):
    if not url.startswith("https://i.ytimg.com/"):
        return None
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            return r.read(3000000)
    except OSError:
        return None


def pixeles(jpg):
    """JPG -> (ancho, alto, función rgb) usando sips, que viene con macOS."""
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a.jpg"), os.path.join(d, "b.bmp")
        with open(a, "wb") as f:
            f.write(jpg)
        subprocess.run(["/usr/bin/sips", "-s", "format", "bmp", a, "--out", b], capture_output=True, timeout=30)
        if not os.path.exists(b):
            return None
        with open(b, "rb") as f:
            m = f.read()
    inicio, = struct.unpack_from("<I", m, 10)
    ancho, alto = struct.unpack_from("<ii", m, 18)
    bits, = struct.unpack_from("<H", m, 28)
    paso, fila = bits // 8, (ancho * bits // 8 + 3) // 4 * 4
    arriba = alto < 0
    alto = abs(alto)

    def rgb(x, y):
        o = inicio + (y if arriba else alto - 1 - y) * fila + x * paso
        return m[o + 2], m[o + 1], m[o]
    return ancho, alto, rgb


def huellas(jpg, columnas=5, filas=5):
    p = pixeles(jpg)
    if not p:
        return []
    ancho, alto, rgb = p
    w, h = 160, 90
    salida = []
    for f in range(min(filas, alto // h)):
        for c in range(min(columnas, ancho // w)):
            salida.append([rgb(c * w + 10 + i * 20, f * h + 9 + j * 18) for j in range(5) for i in range(8)])
    return salida


def negra(h):
    return max(max(p) for p in h) < 12


def medir(cuadros_por_lamina, paso):
    """Porcentaje de fotogramas que cambian respecto al anterior, viveza del color y brillo."""
    cambios = total = 0
    todos = []
    for cuadros in cuadros_por_lamina:
        cuadros = [c for c in cuadros if not negra(c)]
        todos += cuadros
        for a, b in zip(cuadros, cuadros[1:]):
            d = sum(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q)) / (3 * len(a))
            cambios += d > UMBRAL
            total += 1
    if total < 8:
        return None
    puntos = [p for c in todos for p in c]
    return {"cambio": round(100 * cambios / total), "paso": paso,
            "viveza": round(sum(max(p) - min(p) for p in puntos) / len(puntos)),
            "brillo": round(sum(sum(p) for p in puntos) / 3 / len(puntos))}


def url_lamina(tira, n):
    return re.sub(r"/M\d+\.jpg", "/M%d.jpg" % n, tira["url"])


def analizar(ficha):
    tira = ficha.get("tira")
    if not tira:
        return None
    n = tira["laminas"]
    cuales = range(n) if n <= MAX_LAMINAS else sorted({round(i * (n - 1) / (MAX_LAMINAS - 1)) for i in range(MAX_LAMINAS)})
    with ThreadPoolExecutor(4) as ex:
        jpgs = [j for j in ex.map(bajar, [url_lamina(tira, i) for i in cuales]) if j]
    return medir([huellas(j) for j in jpgs], tira["paso"])
