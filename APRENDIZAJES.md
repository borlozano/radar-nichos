# Lo que hemos aprendido

Cada fila: qué falló, qué se hace ahora y qué lo vigila.

| Qué falló | Qué se hace ahora | Vigilancia |
|---|---|---|
| El filtro de búsqueda con `==` codificado se ignoraba y salían vídeos viejos | Filtro sin relleno: `EgQIBBAB` (mes), `CAMSBAgEEAE` (mes por visitas) | Descarte "demasiado antiguo" en cada puntuación |
| Buscar Shorts con filtro daba 0 | Páginas de etiqueta `/hashtag/x/shorts`. Traen mucho contenido ajeno | Clasificación obligatoria |
| "Canales pequeños" daba 100 a casi todo | Proporción sin tope | Mirar que las notas de un criterio no salgan todas iguales |
| El tema se decidía por la búsqueda: 1 de cada 5 vídeos no era del nicho | Lo decide el contenido | `puntuar` se para si falta clasificar más del 5 % |
| Títulos ambiguos | 3 fotogramas públicos por vídeo en láminas | Segunda pasada a ciegas (primera: 46 de 48) |
| Un vídeo encontrado por dos búsquedas contaba dos veces | Cada vídeo cuenta una vez, en el idioma de su audio | Prueba `test_recategorizar` |
| La segunda búsqueda de Biografías ("la vida de…") traía viajes y famosos | Búsquedas nuevas; tras cada escaneo, cambiar la que traiga más "fuera" | Recuento "fuera" por nicho |
| Los nichos iniciales eran una lista editorial | Barrido amplio por visitas, sin lista | Paso 1 de cada escaneo |
| Repetir `puntuar` tras rotar la exploración borraba esos temas | Se guarda el estado previo y se repite desde él | Automático en `puntuar` |
| "El 2D rinde 1,6×" salía de nichos donde los dos estilos casi no coinciden | Comparar solo dentro del mismo nicho e idioma, por canal y barajando etiquetas (`radar/contraste.py`) | No afirmar que un estilo gana si `p` ≥ 0,05 o hay menos de 30 canales comparables por estilo |
| Al exigir 500 visitas solo se veían supervivientes | Para comparar estilos, muestra al azar que incluye fracasos (`radar/muestra_estilos.py`) | La muestra no usa las visitas para elegir |
| "0 % con indicios de IA" se leía como "no hay IA": solo 1 de 53 vídeos claramente realistas con IA lo dice en su texto | El estilo por fotogramas manda; el texto es solo un indicio | Nunca filtrar por la etiqueta IA |
| En vídeos firmados por varios canales, la herramienta corta los suscriptores (4,56 M → 456) y parecían éxitos de canales diminutos | Esa cifra no se usa; las dudosas ya guardadas se vuelven a pedir | Prueba `test_suscriptores_cortados`. Mirar siempre el top de "sorpresas": un canal famoso ahí delata un error |
| El panel enseñaba como ejemplo vídeos de la NASA y de personas a cámara (40 de 60 «más vistos») aunque ya estaban clasificados como grabados | Cada largo se revisa con fotogramas (`radar.laminas ia` → `datos/ia.json`: si / posible / no). Ejemplos y «Canales pequeños» solo usan si y posible | `puntuar` se para si faltan más del 5 % por revisar; prueba `test_solo_ia_en_los_ejemplos`; quien escribe «NOT AI» o «SIN IA» queda fuera |
| Los 16 nichos iniciales eran una elección editorial y faltaban temas que ya triunfan con IA (Biblia, prehistoria, estoicismo) | El barrido amplio va antes de los nichos y sus temas nuevos se escanean igual que los demás (`--solo`) | El barrido solo enseña ganadores: nunca puntuar un nicho con él, solo proponerlo |
| Se dijo que el 2D rendía mejor; con muestra equilibrada (120 dibujo, 101 realistas, mismos temas e idiomas) no hay diferencia demostrada: 1,10 veces, p=0,83 | Comparar siempre dentro del mismo tema e idioma y clasificar sin mirar visitas | No recomendar un estilo como ganador. Repetido con fechas y suscriptores (119 y 98): visitas al día 1,02 veces, p=0,96. Única pista: en canales pequeños, 14 de 111 de dibujo pasan de 10.000 visitas y 5 de 92 realistas (p=0,04, pero es una de cinco pruebas): hay que repetirla con otra muestra |
| La regla «ficción fuera» escondía un posible ganador: historias animadas «¿y si…?», con canales de menos de 10.000 suscriptores y cientos de miles de visitas | Nicho propio `historias-y-si` | Tras cada escaneo, mirar lo más visto de `fuera` hecho con animación o IA antes de darlo por descartado |
| Vídeos escaneados con los temas nuevos se tiraban al puntuar al día siguiente («búsqueda desconocida») | `puntuar` conserva también los temas activos y los retirados | Prueba `test_busqueda_retirada_no_se_tira` y parada si se pierde más del 1 % |
| Un encargo con hora de fin dependía de estar atento | `RADAR_HASTA=2026-12-30T05:28` corta las peticiones a esa hora | Prueba `test_hora_limite` |

## Nichos por probar en el próximo escaneo
Salen del barrido, que solo enseña ganadores: son pistas, no notas.
- **Supervivencia real narrada** (accidentes, náufragos, selva): 752.000 visitas con 1.650 suscriptores (3D), 374.000 con 1.540.
- **«Sobreviví 100 días en…» animado**: 780.000 con 8.640 suscriptores, 1,1 millones con 10.300. Cercano a `historias-y-si`.
- **«Cada tipo de X, explicado»**: es un formato, no un tema. 330.000 con 305 suscriptores, 284.000 con 1.070.

## Trucos que ahorran tiempo o tokens
- Una búsqueda "plana" devuelve 100 vídeos con visitas en una sola petición. Los detalles, solo de los que interesen.
- La respuesta de cada vídeo ya trae categoría, capítulos, idioma del audio, tira de fotogramas y gráfico de lo más repetido.
- 40 vídeos por captura (`laminas estilos`): unos 500 vídeos en 13 imágenes.
- El ritmo de montaje lo calcula el Mac (`radar/edicion.py`), sin tokens.
