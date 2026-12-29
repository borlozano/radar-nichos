"""Estilo visual de los vídeos largos y qué tal funciona cada uno.

python3 -m radar.estilos guardar F   -> líneas "id estilo"
python3 -m radar.estilos resumen     -> tabla en pantalla
"""
import sys
from collections import defaultdict
from statistics import median

from radar.comun import guardar, leer, ruta

P = ("datos", "estilos.json")
# nombre visible y si se puede hacer sin grabar a nadie
ESTILOS = {
    "dibujo-2d": ("Dibujo animado 2D", True), "monigotes": ("Monigotes de palo", True),
    "ia-ilustrada": ("Ilustración con IA (grabado, cómic, pintura)", True),
    "ia-realista": ("Escenas realistas con IA", True), "3d": ("Animación 3D", True),
    "grafico-texto": ("Mapas, gráficos o texto", True), "imagen-fija": ("Imagen fija con voz", True),
    "presentador": ("Persona a cámara", False), "imagen-real": ("Imagen real o de archivo", False)}
MINIMO = 8


def resumen(videos, estilos):
    """Compara cada vídeo con el vídeo típico de su nicho e idioma, para no confundir estilo con tema."""
    largos = [v for v in videos if v["formato"] == "largo" and v["id"] in estilos]
    grupos = defaultdict(list)
    for v in largos:
        grupos[v["nicho"], v["idioma"]].append(v["por_dia"])
    por_estilo = defaultdict(list)
    for v in largos:
        g = grupos[v["nicho"], v["idioma"]]
        if len(g) >= 5:
            por_estilo[estilos[v["id"]]].append(dict(v, relativo=v["por_dia"] / max(median(g), 1)))
    salida = []
    for e, vs in por_estilo.items():
        peq = [v for v in vs if v["subs"] and v["subs"] <= 100000]
        exitos = sum(v["visitas"] >= 1000 and v["visitas"] > v["subs"] for v in peq)
        dur = [v["duracion"] for v in vs if v.get("duracion")]
        mejores = sorted((v for v in peq if v["visitas"] > v["subs"]), key=lambda v: -v["por_dia"])
        unicos = list({v["canal"]: v for v in reversed(mejores)}.values())
        unicos.sort(key=lambda v: -v["por_dia"])
        salida.append({"id": e, "nombre": ESTILOS[e][0], "sin_grabar": ESTILOS[e][1], "n": len(vs), "canales": len({v["canal"] for v in vs}),
                       "mediana_dia": round(median(v["por_dia"] for v in vs)), "relativo": round(median(v["relativo"] for v in vs), 2),
                       "peq": len(peq), "exitos": exitos, "peq_dia": round(median(v["por_dia"] for v in peq)) if peq else None,
                       "minutos": round(median(dur) / 60) if dur else None, "fiable": len(vs) >= MINIMO,
                       "ejemplos": [{k: v[k] for k in ("id", "titulo", "canal", "visitas", "subs", "dias", "idioma", "nicho")} for v in unicos[:4]]})
    return sorted(salida, key=lambda x: -x["relativo"])


def main():
    if sys.argv[1] == "guardar":
        estilos = leer(ruta(*P), {})
        for linea in open(sys.argv[2], encoding="utf-8"):
            if linea.strip():
                vid, e = linea.split()
                if e not in ESTILOS:
                    raise SystemExit("Estilo desconocido: " + linea)
                estilos[vid] = e
        guardar(ruta(*P), estilos)
        print("Con estilo:", len(estilos))
    else:
        for e in leer(ruta("datos", "informe.json"))["estilos"]:
            print({k: v for k, v in e.items() if k != "ejemplos"})


if __name__ == "__main__":
    main()
