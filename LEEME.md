# Radar de nichos para vídeo con IA

Analiza vídeos recientes de YouTube, puntúa nichos y publica una web.

**Los escaneos automáticos y Apify están desactivados.** GitHub solo publica la web.

## Hacer un escaneo nuevo
Se hace en el Mac con yt-dlp, dentro de una zona aislada, sin cuentas ni descargas de vídeo. Unos 300 vídeos tardan algo más de una hora.
1. `python3 -m radar.recoger_local --maximo 300 --largos 10 --shorts 10`. Para escanear solo algunos nichos, añade `--continuar --solo historias-y-si`. Para que pare a una hora, pon delante `RADAR_HASTA=2026-12-30T05:28`.
2. Pide a Claude que clasifique tema, estilo y aspecto de IA siguiendo `CLAUDE.md` y `config/categorias.md`.
3. `python3 -m radar.puntuar`
4. Guarda los cambios en GitHub y republica la web.

Si aparece "PARADA", YouTube ha frenado las peticiones: no insistas ese día.
Lo más fácil es pedírselo a Claude. Las ideas de vídeo están en `config/ideas.json`.

## Republicar la web
En GitHub: **Actions** → **Radar de nichos** → **Run workflow**. No escanea ni gasta.

## Cambiar nichos o pesos
Edita `config/nichos.json`. Los pesos deben sumar 100.

## Límites
- Es una muestra de búsquedas, no todo YouTube.
- "Indicios de IA" es una estimación.
- La tendencia necesita 4 semanas de datos.
