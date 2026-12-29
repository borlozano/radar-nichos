"""Mete el último informe dentro de la página y la deja lista en _site/."""
import json
import os

from radar.comun import leer, ruta


def generar(informe, ideas, plantilla):
    datos = json.dumps({"informe": informe, "ideas": ideas}, ensure_ascii=False)
    # Los títulos vienen de terceros: así no pueden cerrar la etiqueta y colar código.
    datos = datos.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return plantilla.replace("__DATOS__", datos)


def main():
    with open(ruta("web", "index.html"), encoding="utf-8") as f:
        plantilla = f.read()
    html = generar(leer(ruta("datos", "informe.json")), leer(ruta("config", "ideas.json"), {}), plantilla)
    os.makedirs(ruta("_site"), exist_ok=True)
    with open(ruta("_site", "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    print("Web lista en _site/index.html")


if __name__ == "__main__":
    main()
