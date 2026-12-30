# Cómo se clasifica cada vídeo

El tema lo decide el **contenido**, no la búsqueda que lo encontró. Claude lee título, canal, descripción,
etiquetas, capítulos y categoría de YouTube, y da un veredicto por vídeo: un nicho, `fuera` o `dudoso`.
`fuera` y `dudoso` no puntúan.

## Qué entra en cada nicho
- **imperio-romano**: Roma antigua y Bizancio.
- **antiguo-egipto**: Egipto faraónico, momias, pirámides, Cleopatra en Egipto.
- **civilizaciones-perdidas**: culturas antiguas distintas de Roma y Egipto, ruinas, teorías sobre civilizaciones olvidadas.
- **edad-media**: vida, guerras y personajes medievales. Un rey concreto posterior va a biografías.
- **segunda-guerra-mundial**: 1939-1945 y sus consecuencias directas.
- **biografias**: vida de una persona histórica o ya fallecida. Famosos actuales, youtubers y "evolución" de fotos: fuera.
- **espacio**: astronomía y exploración espacial.
- **que-pasaria-si**: hipótesis de ciencia, historia o sociedad. Las historias de ficción van a historias-y-si; anime y noticias políticas: fuera.
- **historias-y-si**: ficción animada con un personaje en una situación imposible («¿y si volvieras a la primaria con la mente de…?»). Juegos, personajes de otras marcas (anime, Marvel, Harry Potter) y vídeos con actores: fuera. Si el centro es una leyenda, va a leyendas-terror.
- **cuerpo-humano**: funcionamiento y curiosidades del cuerpo.
- **animales**: fauna. El mar profundo y la vida marina en general van a oceano-profundo.
- **oceano-profundo**: mar, criaturas marinas y profundidades.
- **historias-biblicas**: relatos, personajes y pasajes de la Biblia. Las películas hechas con IA entran; sermones, debates y cine rodado: fuera.
- **prehistoria**: humanos prehistóricos, dinosaurios y fauna extinta. Juegos y vídeos infantiles: fuera.
- **estoicismo**: filosofía estoica y hábitos o lecciones de vida narrados. Médicos y entrenadores a cámara: fuera.
- **psicologia**: conducta, mente y relaciones explicadas.
- **true-crime**: crimen real con caso identificado. Vídeos de cámaras policiales: fuera.
- **desapariciones**: el centro es alguien que desapareció, sin crimen resuelto.
- **leyendas-terror**: folclore, leyendas urbanas y relatos de miedo.
- **misterios-sin-resolver**: enigmas y recopilaciones que no son solo desapariciones ni un crimen.

Fuera siempre: humor y animaciones con decorado histórico, vídeos en otro idioma, etiquetas usadas solo para atraer visitas.

## Pasos tras cada escaneo
1. `python3 -m radar.clasificar pendientes` y guardar los veredictos con `guardar archivo`.
2. `python3 -m radar.laminas dudosos`: 3 fotogramas públicos por vídeo, varios por imagen, para resolver los dudosos.
3. `python3 -m radar.laminas muestra 48`: segunda pasada a ciegas. Si coincide menos del 90 %, revisar las reglas.
4. `python3 -m radar.puntuar`. Se niega a puntuar si falta por clasificar más del 5 %.
