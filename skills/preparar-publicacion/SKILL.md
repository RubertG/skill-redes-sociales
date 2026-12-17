---
name: preparar-publicacion
description: Redacta caption, hashtags y fecha sugerida por red para un video ya registrado, crea las publicaciones y las lleva hasta aprobado con la persona. Usar después de registrar-clip.
---

# preparar-publicacion

Convierte un video registrado en publicaciones listas para aprobar, una por red. No programa: eso es `programar-y-sincronizar`.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Pasos

1. Identifica el video (`python tools/redes.py video-listar --sin-publicar` si la persona no dice cuál).
   Si el video salió de una idea (`python tools/redes.py idea-listar --todas --json`, la que tiene ese `video_id`), parte de ella: su `tipo` dice si va como reel, historia o video largo, y su `gancho`, `remate` y `texto_borrador` son la base del caption y del texto en pantalla.
2. Lee `marca/voz.md`, `marca/pilares.md`, `marca/nunca-se-publica.md`, `marca/kpi.md` y `config/marca.yaml` (redes activas y su modo).
3. Para cada red activa propón un borrador propio, no el mismo texto copiado:
   - Caption en la voz de la marca, con la acción que sirve al KPI (por ejemplo un enlace `wa.me` si el KPI son consultas).
   - Hashtags.
   - Fecha sugerida. Si existe `seguimiento/` con horarios que funcionaron, úsalos; si no, propón una y di que es una hipótesis.
   - Respeta los límites de cada red. Si dudas de uno, verifícalo en vez de afirmarlo.
   - YouTube exige título: propónlo y guárdalo con `--titulo`.
4. Muestra los borradores juntos y deja que la persona los edite. Aplica los cambios que pida.
5. Cuando la persona los acepte, crea y avanza cada publicación:
   ```
   python tools/redes.py pub-nueva ID --red instagram --caption "..." --hashtags "a,b" --fecha-sugerida 2026-12-05T19:00 --programador zernio
   python tools/redes.py pub-estado ID-corto-instagram propuesto
   ```
   Si hay un espacio abierto para esa red (`python tools/redes.py espacio-listar --json`) y la publicación es lo que se había planificado, propón cubrirlo y hazlo cuando la persona diga que sí. Así la publicación hereda el evento del calendario y, si no tiene fecha, la fecha del espacio:
   ```
   python tools/redes.py espacio-cubrir ESPACIO ID-corto-instagram
   ```
   El `--programador` sale de `config/marca.yaml` para esa red. `ID-corto-instagram` es el formato que muestra `listar` (los primeros 8 caracteres del video, un guion y la red); también sirve el id largo que imprime `pub-nueva`.
6. Aprobar lo hace la persona, no tú. Cuando diga que sí, pídele que corra en su propia terminal (no con `!` ni a través de ti):
   ```
   python tools/redes.py pub-estado ID-corto-instagram aprobado
   ```
   El script le pide escribir `apruebo ID-corto-instagram`. Si lo corres tú, se niega porque no hay terminal: no intentes saltarte ese paso. Si el script rechaza el paso por otra razón (por ejemplo, aptitud sin firmar), explica por qué y no lo fuerces.
   También puede aprobar en el panel (doble clic en «Abrir panel» y arrastrar la tarjeta a Aprobada): es lo mismo y basta con una de las dos vías. Antes de pedir la aprobación, mira `listar`: si ya quedó aprobada desde el panel, no se la pidas otra vez.
7. Cierra con `python tools/redes.py listar` y di qué quedó aprobado y qué sigue en propuesto.

## Reglas

- Claude propone. "Aprobado" lo dice la persona.
- Un aprobado vence a los 15 días (o lo que diga `config/plazos.yaml`) y vuelve a propuesto: avísalo si hay fechas lejanas.
- Precios, disponibilidad y promesas no se inventan: si el caption los necesita, pregunta.
