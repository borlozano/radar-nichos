# Radar de nichos para vídeo con IA

Analiza vídeos recientes de YouTube, puntúa nichos y publica una web.

**Los escaneos automáticos y Apify están desactivados.** GitHub solo publica la web.

## Republicar la web
En GitHub: **Actions** → **Radar de nichos** → **Run workflow**. No escanea ni gasta.

## Cambiar nichos o pesos
Edita `config/nichos.json`. Los pesos deben sumar 100.

## Límites
- Es una muestra de búsquedas, no todo YouTube.
- "Indicios de IA" es una estimación.
- La tendencia necesita 4 semanas de datos.
