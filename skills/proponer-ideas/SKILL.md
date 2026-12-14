---
name: proponer-ideas
description: Propone ideas concretas de videos, fotos o historias para la marca a partir de las semillas de la investigación del nicho, sus pilares, próximos eventos, lo que ya funcionó y lo que falta, con gancho, desarrollo, remate y qué grabar. Usar cuando la persona no sabe qué publicar o al planificar el contenido.
---

# proponer-ideas

Convierte el contexto de la marca en propuestas específicas, listas para grabar. Se apoya en lo que ya se sabe: no inventa de cero ni repite lo reciente.

Se llama desde la raíz de la marca. Las ideas se guardan con `python tools/redes.py idea-nueva`. En Windows, si `python` no existe, usa `py -3 tools/redes.py ...`.

## Qué mirar antes de proponer

1. `marca/pilares.md`, `voz.md`, `audiencia.md`, `kpi.md`, `nunca-se-publica.md`, `config/atributos.json` y `config/marca.yaml` (canal de contacto).
2. La investigación más reciente: el archivo más nuevo de `referencias/hallazgos/` (sección `## Semillas` y los desarmes). Si tiene menos de 25 días, sus semillas van primero en el orden de respaldo, con su puntaje a la vista, y se desarrollan a partir de su desarme. Si es más viejo, úsalo como contexto y dilo.
3. Lo que viene: `python tools/redes.py evento-listar --dias 21`.
4. Lo que ya hay: `idea-listar --todas` (para no repetir títulos), `video-listar --sin-publicar` (material sin usar) y `listar` (qué se publicó y cuándo).
5. Lo que funcionó: `referencias/ganchos.md` y las métricas de `listar --estado publicado --json`. Cuenta solo lo confirmado como confirmado.
6. Huecos: pilares sin aparecer en los últimos 30 días, días del horizonte sin nada programado, y ritmo frente al mínimo semanal de `config/plazos.yaml`.

## Cómo proponer

Pregunta una sola cosa si hace falta: restricciones de hoy (tiempo, qué se puede grabar, ánimo). No hagas un cuestionario.

Entrega las propuestas que el contexto justifique (por lo general entre 3 y 8, sin tope fijo; no rellenes), mezclando formatos y **ordenadas de mayor a menor respaldo**: primero las semillas de una investigación reciente (de mayor a menor puntaje) y las apoyadas en evidencia propia o en un evento cercano, luego las que dependen de una referencia vieja o de una corazonada. Empieza con una lista o tabla corta que muestre, por idea, el título, el **tipo** (reel, historia, imagen, carrusel, etc.) y el respaldo, para que se vea la mezcla de un vistazo. Después va el detalle de cada una con:

- **Título** corto.
- **Tipo y duración:** reel, video, short, historia, imagen o carrusel (con el nombre que usa la red), y cuántos segundos o cuántas imágenes.
- **Gancho (0 a 3 s):** qué se ve y qué se dice, escrito de forma concreta, más el texto en pantalla.
- **Desarrollo:** 3 a 5 momentos con su tiempo aproximado (por ejemplo, "3 a 8 s: ..."), qué se ve y qué se dice.
- **Remate o llamado a la acción:** cómo cierra, más el texto en pantalla. Sin precios; manda al canal de contacto de `config/marca.yaml`.
- **Borrador del texto de la publicación:** con la voz de la marca, marcado como borrador para aprobar.
- **Qué hay que grabar:** dónde, con quién, qué material, si sirve material existente (`video-listar --sin-publicar`) y en cuánto tiempo.
- **Pilar y por qué ahora:** el evento, el hueco o la señal que la justifica.
- **Riesgos:** qué atributos de la marca va a tocar (permisos, música, datos, etc.).
- **Origen:** semilla del nicho (con enlace y puntaje), evento, pilar u ocurrencia propia.

Calidad: lo genérico no sirve. "Haz un detrás de cámaras" no es una idea; "graba los 20 segundos antes de salir al escenario, con el cantante diciendo qué le da miedo" sí. Incluye siempre una o dos propuestas más arriesgadas y márcalas. El orden es una sugerencia: la persona elige qué grabar y qué gancho usar, y puede pedir más, variaciones de un gancho o una tanda totalmente creativa tuya; en ese caso invéntalas con libertad y di que son ocurrencias tuyas, sin respaldo de datos. Se afinan conversando. Respeta la voz de la marca y `nunca-se-publica.md`. No propongas nada que dependa de algo que la marca no puede hacer.

## Después

1. La persona elige. Cada elegida se guarda **completa**, con todo lo que se propuso, para que quede lista para grabar y programar sin volver a la conversación:
   ```
   python tools/redes.py idea-nueva --titulo "..." --origen propia|evento|nicho --pilar "..." \
     --tipo reel --duracion "15 s" --descripcion "de qué trata y qué se ve" \
     --gancho "..." --desarrollo "3-8 s: ...; 8-13 s: ..." --remate "..." \
     --que-grabar "dónde, con quién, material" --texto "borrador del texto de la publicación" \
     [--referencia-url URL]
   python tools/redes.py idea-estado ID elegida
   ```
   `--tipo` es la pieza concreta: `reel`, `short`, `video_corto`, `video_largo`, `historia`, `carrusel`, `foto` u `otro` (imagen va como `foto`); el formato general sale solo. `idea-estado ID elegida` se niega si faltan tipo, descripción o gancho: complétalos con `idea-editar ID --tipo ... --descripcion ... --gancho ...`. Si viene de una semilla del nicho, guarda la fuente con `--referencia-url`. Si el tope de ideas vivas está lleno, no fuerces: propón qué descartar o convertir antes.
2. Las descartadas no se guardan; si la persona quiere recordarlas, guárdalas y márcalas `descartada`.
3. Si `config/marca.yaml` tiene `whatsapp` activo y la persona quiere las ideas en su WhatsApp: muestra `python tools/redes.py aviso-ideas ID...` (vista previa), revisa que nada choque con `nunca-se-publica.md` y, solo con su sí explícito, repite con `--enviar`. El mensaje lleva el tipo, la duración, de qué trata, el gancho, el desarrollo, el remate, qué grabar y el texto. Ver `../programar-y-sincronizar/references/whatsapp.md`.
4. Cuando el video esté grabado: `registrar-clip`, y al crear la ficha del video, `idea-estado ID convertida --video ID_DEL_VIDEO`.

## Reglas

- Propones, la persona decide qué se graba.
- Si una propuesta depende de una tendencia o de un dato externo, verifícalo antes de afirmarlo y cita la fuente.
- Si no hay suficiente contexto (sin pilares, sin audiencia), dilo y propón correr primero `iniciar-marca` o `investigar-nicho`.
