"""Láminas con 3 fotogramas públicos por vídeo para revisar los dudosos de un vistazo. No descarga vídeos.

python3 -m radar.laminas dudosos          -> _site/revision.html con los dudosos
python3 -m radar.laminas muestra 48       -> muestra al azar, sin enseñar el veredicto anterior
python3 -m radar.laminas ia               -> los largos sin revisar si parecen hechos con IA, 28 por pantalla
python3 -m radar.laminas estilos          -> los largos sin estilo, 40 por pantalla de 1300x1300
"""
import html
import random
import sys

from radar.clasificar import P_CAT, pista
from radar.comun import leer, ruta


def lamina(videos):
    celdas = []
    for i, v in enumerate(videos):
        fotos = "".join('<img src="https://i.ytimg.com/vi/%s/mq%d.jpg">' % (v["id"], n) for n in (1, 2, 3))
        texto = " ".join([str(v.get("title") or "") if v.get("_titulo") else "", pista(v, 170)])
        celdas.append("<div><b>%d</b> %s<p>%s</p></div>" % (i, fotos, html.escape(texto[:260])))
    return ('<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer"><style>body{margin:4px;font:12px/1.25 system-ui;'
            'display:grid;grid-template-columns:repeat(3,1fr);gap:6px}div{border:1px solid #bbb;padding:3px;height:150px;overflow:hidden}'
            'img{width:30%%;height:72px;object-fit:cover}p{margin:2px 0}</style>%s' % "".join(celdas))


def lamina_estilos(videos):
    """Compacta: 5 columnas, 3 fotogramas y el título. Con 1300x1300 caben 40 vídeos por captura."""
    celdas = ['<div><b>%d</b> %s<br>%s</div>' % (i, "".join(
        '<img src="https://i.ytimg.com/vi/%s/mq%d.jpg">' % (v["id"], n) for n in (1, 2, 3)),
        html.escape(str(v.get("title") or v.get("titulo"))[:44])) for i, v in enumerate(videos)]
    return ('<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer"><style>body{margin:0;font:11px/1.1 system-ui;'
            'display:grid;grid-template-columns:repeat(5,1fr);gap:2px}div{position:relative;height:160px;overflow:hidden;border:1px solid #999}'
            'img{width:50%%;height:72px;object-fit:cover;float:left}b{position:absolute;right:4px;bottom:22px;font-size:26px}</style>%s' % "".join(celdas))


def lamina_ia(videos):
    """Fotogramas grandes para decidir si las imágenes parecen hechas con IA. 28 vídeos por captura de 1300x1300."""
    celdas = ['<div><b>%d</b>%s<p>%s · %s</p></div>' % (i, "".join(
        '<img src="https://i.ytimg.com/vi/%s/mq%s.jpg">' % (v["id"], n) for n in (1, 2, 3)),
        html.escape(str(v.get("title"))[:52]), html.escape(str(v.get("channelName"))[:22])) for i, v in enumerate(videos)]
    return ('<!doctype html><meta charset="utf-8"><meta name="referrer" content="no-referrer"><style>body{margin:0;font:11px/1.1 system-ui;'
            'display:grid;grid-template-columns:repeat(4,1fr);gap:2px}div{position:relative;height:184px;overflow:hidden;border:1px solid #999}'
            'img{width:50%%;height:90px;object-fit:cover;float:left}p{margin:2px;float:left;width:47%%}b{position:absolute;right:4px;bottom:2px;font-size:26px}</style>%s' % "".join(celdas))


def main():
    categorias = leer(ruta(*P_CAT), {})
    videos = {v["id"]: v for v in leer(ruta("datos", "bruto.json"), [])}
    pinta = lamina
    if sys.argv[1] == "estilos":
        estilos = leer(ruta("datos", "estilos.json"), {})
        extra = leer(ruta("datos", "bruto_detalles.json"), {})
        elegidos = [v for i, v in {**extra, **videos}.items() if i in categorias and categorias[i] not in ("fuera", "dudoso")
                    and v["type"] == "video" and i not in estilos]
        pinta = lamina_estilos
    elif sys.argv[1] == "ia":
        from radar.puntuar import subs_fiables
        estilos, vistos = leer(ruta("datos", "estilos.json"), {}), leer(ruta("datos", "ia.json"), {})
        elegidos = [v for i, v in videos.items() if i in estilos and i not in vistos and categorias.get(i) not in (None, "fuera", "dudoso")
                    and estilos[i] != "presentador" and not (estilos[i] == "imagen-real" and (subs_fiables(v) or 0) > 200000)]
        pinta = lamina_ia
    elif sys.argv[1] == "dudosos":
        elegidos = [dict(videos[i], _titulo=1) for i in sorted(categorias) if categorias[i] == "dudoso" and i in videos]
    else:
        candidatos = sorted(i for i in categorias if i in videos and categorias[i] != "dudoso")
        elegidos = [videos[i] for i in random.Random(2026).sample(candidatos, int(sys.argv[2]))]
    with open(ruta("_site", "revision.html"), "w", encoding="utf-8") as f:
        f.write(pinta(elegidos))
    with open(ruta("_site", "revision_ids.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(v["id"] for v in elegidos))
    print(len(elegidos), "vídeos en la lámina")


if __name__ == "__main__":
    main()
