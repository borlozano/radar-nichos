# Radar de nichos para vídeo con IA

Cada lunes analiza unos 900 vídeos recientes de YouTube, puntúa nichos y actualiza una web. No hay que hacer nada.

## Lanzarlo a mano
En GitHub: pestaña **Actions** → **Radar de nichos** → **Run workflow** → elige el modo:
- **prueba**: 2 nichos, máximo 0,50 $. No cambia la web.
- **completo**: todos los nichos, máximo 3,50 $. Actualiza la web.
- **solo-web**: republica la web sin gastar.

## Cambiar nichos o pesos
Edita `config/nichos.json`. Los pesos deben sumar 100. Más nichos o más vídeos cuestan más: unos 0,003 $ por vídeo.

## Si algo falla
La web conserva el último informe y avisa si tiene más de 10 días. Abre la ejecución en rojo en **Actions**:
- *Falta la clave* o *código 401*: revisa el secreto `APIFY_TOKEN_RADAR` (Settings → Secrets and variables → Actions).
- *código 402 o 403*: revisa el crédito y los permisos en Apify.
- *Muy pocos datos*: Apify ha devuelto poco. Prueba al día siguiente.

## La clave de Apify
Solo debe estar en los Secrets de GitHub. No la pegues en archivos, chats ni correos. Si se filtra, cámbiala en Apify.

## Límites
- Es una muestra de búsquedas, no todo YouTube.
- "Indicios de IA" es una estimación.
- La tendencia necesita 4 semanas de datos.
- Apify no es una vía oficial de YouTube y puede dejar de funcionar.
