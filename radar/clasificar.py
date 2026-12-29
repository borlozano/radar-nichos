"""Prepara los vídeos para que Claude los clasifique y guarda sus veredictos.

python3 -m radar.clasificar pendientes   -> lista compacta de lo que falta por clasificar
python3 -m radar.clasificar guardar F    -> lee líneas "id nicho" de F y las guarda
Veredictos: un id de nicho, "fuera" (no es de ninguno) o "dudoso" (no puntúa).
"""
import datetime as dt
import re
import sys

from radar.comun import guardar, leer, lista_nichos, ruta

P_CAT = ("datos", "categorias.json")
ESPECIALES = {"fuera", "dudoso"}


def pendientes(bruto, nichos, categorias, config, ahora):
    """Solo los que podrían puntuar: no se gasta tiempo en los descartados."""
    from radar.puntuar import limpiar
    utiles, _ = limpiar(bruto, nichos, ahora, config["dias_maximos_video"], config["visitas_minimas"])
    crudos = {v["id"]: v for v in bruto}
    salida = {}
    for v in utiles:
        if v["id"] not in categorias:
            salida.setdefault(v["id"], (v, crudos[v["id"]]))
    return list(salida.values())


def pista(crudo, largo):
    """Etiquetas y descripción sin enlaces ni relleno."""
    texto = re.sub(r"https?://\S+|#\S+|\s+", " ", str(crudo.get("text") or ""))
    trozos = [crudo.get("categoria_yt") or "", " / ".join((crudo.get("capitulos") or [])[1:4]),
              ",".join(map(str, (crudo.get("hashtags") or [])[:4])), re.sub(r"\s+", " ", texto).strip()[:largo]]
    return " · ".join(t for t in trozos if t)


def main():
    config = leer(ruta("config", "nichos.json"))
    nichos = lista_nichos(config, leer(ruta("datos", "exploracion.json"), {}))
    categorias = leer(ruta(*P_CAT), {})
    if sys.argv[1] == "pendientes":
        largo = int(sys.argv[2]) if len(sys.argv) > 2 else 90
        lista = pendientes(leer(ruta("datos", "bruto.json"), []), nichos, categorias, config,
                           dt.datetime.now(dt.timezone.utc))
        lista.sort(key=lambda x: (x[0]["nicho"], x[0]["formato"], x[0]["canal"]))
        grupo = None
        for v, crudo in lista:
            if v["nicho"] != grupo:
                grupo = v["nicho"]
                print("##", grupo)
            print(v["id"], v["formato"][0].upper(), v["titulo"][:90], "|", v["canal"][:18], "|", pista(crudo, largo))
    else:
        validos = {n["id"] for n in nichos} | ESPECIALES | {n["id"] for n in lista_nichos(config, {})}
        for linea in open(sys.argv[2], encoding="utf-8"):
            if linea.strip():
                vid, nicho = linea.split()
                if nicho not in validos or not re.fullmatch(r"[\w-]{11}", vid):
                    raise SystemExit("Línea no válida: " + linea)
                categorias[vid] = nicho
        guardar(ruta(*P_CAT), categorias)
        print("Clasificados:", len(categorias))


if __name__ == "__main__":
    main()
