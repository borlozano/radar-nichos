# Radar de nichos — cómo trabajar aquí

Usuario no programador: responder en español sencillo. Objetivo: monetizar YouTube con **vídeo largo** hecho con IA.
Antes de escanear, clasificar o puntuar, lee `APRENDIZAJES.md` y `config/categorias.md`.

**Mejora continua (regla del usuario):** cuando algo falle o aparezca un camino mejor, en el mismo turno
1) arréglalo en el código, 2) añade una comprobación que lo detecte solo (prueba o parada automática),
3) apúntalo en `APRENDIZAJES.md`. No basta con contarlo en el chat.

## Límites
- Sin Apify ni escaneos programados. Solo yt-dlp aislado (`~/.local/share/radar-ytdlp`), sin cuentas, cookies ni descarga de vídeos.
- Un solo proceso pidiendo datos a YouTube a la vez. Pausa mínima 5-9 s. Si sale "PARADA", no insistir ese día.
- El usuario no revisa nada a mano: la fiabilidad se mide con una segunda pasada a ciegas.
- Publicar solo datos propios agregados; `datos/bruto*` nunca se sube.

## Orden de un escaneo
1. `python3 -m radar.barrido`: lo más visto del mes, sin partir de los nichos. Busca ganadores que falten.
2. `python3 -m radar.recoger_local ...`: los nichos.
3. Clasificar tema (`radar.clasificar`, `radar.laminas dudosos`) y estilo (`radar.laminas estilos`, `radar.estilos`) y aspecto de IA (`radar.laminas ia` → `datos/ia.json`).
4. `python3 -m radar.laminas muestra 48`: segunda pasada; por debajo del 90 %, revisar reglas.
   Mira también lo que `puntuar` enseña como "Fuera, pero con éxito": puede ser un nicho que falta.
5. `python3 -m radar.puntuar`, pruebas, `python3 -m radar.generar_web`, mirar la web, commit, push y `gh workflow run radar.yml`.
