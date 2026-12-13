---
name: investigar-nicho
description: Investiga cuentas parecidas a la marca, detecta publicaciones que rindieron mucho más de lo normal en su cuenta, explica por qué y deja semillas de idea con su evidencia, ordenadas de mayor a menor respaldo, para que proponer-ideas las desarrolle. Usar al empezar, una vez al mes o cuando falten ideas.
---

# investigar-nicho

Busca inspiración real en el nicho de la marca. Entrega evidencia: desarmes, ganchos y semillas de idea, no copias ni ideas terminadas. El desarrollo de cada semilla (gancho concreto, estructura, qué grabar) lo hace `proponer-ideas`. Todo lo que afirma debe poder comprobarse con un enlace.

Se llama desde la raíz de la marca. Los números se calculan con `python tools/redes.py puntaje ...`, nunca de cabeza. En Windows, si `python` no existe, usa `py -3 tools/redes.py ...`.

## Reglas

1. Solo contenido público, solo lectura: no sigas cuentas, no des me gusta, no comentes, no escribas a nadie.
2. Nunca inicies sesión por la persona ni escribas sus claves. Si una página pide iniciar sesión, detente y pídele que lo haga ella en el navegador; luego sigue.
3. No copies contenido ajeno: se toma la estructura y la idea del gancho, no el video, el guion ni las palabras. Toda semilla adaptada cita su fuente.
4. No guardes datos personales de quienes comentan ni de personas privadas. Solo cuentas públicas de marcas o creadores.
5. Lee pocas páginas y con calma, a la manera de una persona. Nada de extraer miles de datos: es contra los términos de las redes y no hace falta.
6. Si un sitio falla o se bloquea dos veces, detente y dilo. No insistas en bucle ni busques atajos.
7. Separa lo que viste de lo que supones. Cada dato lleva la fecha de lectura. Si no puedes leer una cifra, dilo en vez de estimarla.
8. Las semillas respetan `marca/nunca-se-publica.md` y los atributos de riesgo de la marca (`config/atributos.json`).

## Dónde leer

WebSearch y WebFetch no leen TikTok Creative Center, Meta Ad Library ni la mayoría de los perfiles. Para eso usa el navegador disponible en la sesión (el integrado o Claude in Chrome, el que la persona prefiera).

- Perfiles públicos de TikTok, Instagram (pestaña de reels), YouTube (videos y Shorts) y páginas de Facebook: vistas, fecha, formato, duración y texto de cada publicación. En Instagram puede pedir iniciar sesión.
- TikTok Creative Center: hashtags, videos y sonidos en tendencia por país. Carga con JavaScript, por eso hace falta navegador.
- Meta Ad Library: qué anuncios tienen activos las cuentas parecidas. Es una señal de lo que les rinde lo suficiente como para pagarlo.
- WebSearch sirve para descubrir cuentas y contexto general, no para leer cifras.

Si no hay navegador disponible, pide a la persona que pegue capturas o las cifras de 10 publicaciones por cuenta. Dilo claro: el análisis es más débil sin lectura directa.

## Cuándo

Primera vez, una vez al mes (la primera semana) o cuando queden menos de 3 ideas. Si ya hay un archivo en `referencias/hallazgos/` de hace menos de 25 días, pregunta si de verdad quiere repetir.

## Pasos

1. Lee `marca/identidad.md`, `pilares.md`, `audiencia.md`, `voz.md`, `kpi.md`, `nunca-se-publica.md`, `referencias/cuentas.md`, `referencias/ganchos.md`, `referencias/linea-base.csv` (si existe) y `config/marca.yaml` (redes).
2. Define el alcance con la persona: qué redes (empieza por una o dos, las que más pesan) y cuántas cuentas (5 a 10). Si `cuentas.md` tiene menos de 5, propón candidatas buscando en la web y en la búsqueda de la propia red, y que ella confirme antes de añadirlas. Una buena lista mezcla cuentas de tamaño parecido al de la marca (sus aciertos sí se pueden repetir) con 2 o 3 más grandes que sirven de aspiración, todas activas en los últimos 30 días y con una audiencia como la de la marca.
3. Por cada cuenta y red, abre el perfil y lee sus últimos 10 a 12 publicaciones, **incluidas las normales**: vistas, me gusta y comentarios si se ven, fecha, tipo de publicación, duración y el texto o gancho. Excluye las fijadas, porque las eligió el dueño (en TikTok llevan la etiqueta "Anclado" en español o "Pinned" en inglés). Anótalas en una tabla de trabajo con la fecha de lectura y una columna **Tipo** con el nombre que usa la red: reel, video, short, historia (o historia destacada), imagen, carrusel o en vivo. No compares puntajes entre tipos distintos sin decirlo: un reel y un carrusel no rinden igual.
4. Para cada publicación que parezca destacar, calcula:
   ```
   python tools/redes.py puntaje --vistas V --historial v1,v2,... --interacciones I --historial-interacciones i1,i2,...
   ```
   El historial son las demás publicaciones de esa cuenta. El puntaje es las vistas del post dividido por la mediana de esa cuenta: de 3 en adelante se mira, de 5 en adelante se estudia. Guarda la mediana de cada cuenta en `referencias/linea-base.csv` (`cuenta,red,fecha,mediana_vistas,n_posts`).
5. Filtra antes de estudiar:
   - Si el aviso dice "muchas vistas con poca interacción", sospecha de impulso pagado o de una audiencia que no engancha. No lo estudies como acierto.
   - Descarta lo patrocinado, y lo que depende de algo que la marca no tiene (un famoso, un sitio, un presupuesto).
   - Con menos de 8 publicaciones de historial, tómalo con cautela y dilo.
6. Desarma las que pasen el filtro (máximo 6 u 8 por sesión). De cada una:
   - **Gancho:** qué se dice o se muestra en los primeros 1 a 3 segundos. Clasifícalo: pregunta directa, contraste o antes y después, "lo que nadie te dice", reto, lista o números, confesión, resultado o prueba, interrupción de patrón, humor de situación, "punto de vista".
   - **Estructura:** los momentos del video (gancho, desarrollo, remate) y su duración.
   - **Distribución:** cuándo se publicó, formato, hashtags, si usa un sonido o tendencia, si es parte de una serie.
   - **Por qué creemos que funcionó:** como hipótesis, nunca como hecho.
   - **Qué se puede adaptar y qué no** para esta marca.
7. **Semillas de idea.** Una semilla es el punto de partida de una idea, no la idea terminada. Cada una lleva:
   - **Título** corto.
   - **Publicación fuente:** enlace y puntaje. Las originales dicen "sin fuente".
   - **Qué se toma:** la estructura o el gancho de lo estudiado.
   - **Qué cambia para la marca:** cómo se lleva a su contenido, su voz y su gente.
   - **Tipo:** reel, video, short, historia, imagen o carrusel.
   - **Pilar.**
   - **Riesgos:** qué atributos de la marca toca (permisos, música, datos, etc.).

   Preséntalas en una sola lista de mayor a menor respaldo: primero las adaptadas con más puntaje, luego las demás según su fuerza, con el puntaje a la vista cuando exista. Sin cupo fijo y sin rellenar: si solo una publicación pasó el filtro, entrega solo las semillas que salgan de ella y dilo. Al final van las **originales**, marcadas "sin fuente": salen de los pilares, de los próximos eventos (`python tools/redes.py evento-listar --dias 21`), de preguntas que hace la audiencia o de huecos en el calendario. La persona puede comentar, descartar o pedir variaciones; si pide más, genéralas marcando que no vienen de un hallazgo.
8. **No guardes ideas.** Esta skill no usa `idea-nueva`: las semillas quedan en el archivo de hallazgos (paso 9) y `proponer-ideas` las convierte en ideas listas para grabar y las guarda.
9. Escribe `referencias/hallazgos/AAAA-MM.md` con la tabla de trabajo (con su columna Tipo), los desarmes y una sección `## Semillas` con todas las semillas en el orden del paso 7 (incluidas las "sin fuente"; quita las que la persona descartó). Agrega a `referencias/ganchos.md` los ganchos nuevos como **hipótesis sin confirmar**. Un gancho pasa a confirmado cuando una publicación propia que lo usó supera 3 veces la mediana propia (lo mide `registrar-metricas`). Mantén `ganchos.md` en 15 entradas o menos: quita primero las descartadas o las más débiles.
10. Cierra en pocas líneas, sin jerga: qué cuentas leíste, qué patrones viste y cuántas semillas quedaron en el archivo. El siguiente paso recomendado es siempre `proponer-ideas`, para desarrollar las semillas.

## Si algo no sale

- Sin acceso a una red: sigue con las otras y dilo en el resumen.
- Cifras que no se ven (por ejemplo vistas ocultas): marca "sin dato" y no calcules puntaje de esa cuenta.
- Nada supera el puntaje 3 en ninguna cuenta: es un resultado válido. Dilo y trabaja con los patrones de distribución y con las ideas originales.
- TikTok con el navegador automatizado: la página individual de un video suele no cargar. Lee la descripción del atributo `alt` de la imagen de cada video en la grilla del perfil, y las vistas desde `[data-e2e=video-views]`.
- Las cuentas oficiales en TikTok suelen tener otro usuario que en Instagram. Búscalas en `tiktok.com/search/user?q=...` con el navegador, no con WebSearch.
