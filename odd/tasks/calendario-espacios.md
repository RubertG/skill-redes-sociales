# calendario-espacios

Objective: show planned and scheduled posts in a per-brand calendar (Linear WEB-83). Branch `feat/calendario-espacios`.
Delivery: ask-on-risk. Test runner: `python -m unittest discover -s tests`.

## Specs

- S1. New "espacio" record in `redes.py` for planned content that has no publication yet: `fecha`, `red`, `formato`, tentative `titulo`, origin (idea or event), `estado` `abierto` / `cubierto` / `cancelado`, `pub_id`, `calendario_evento_id`. Commands: `espacio-nuevo`, `espacio-listar`, `espacio-editar`, `espacio-estado`, `espacio-cubrir`.
- S2. "Cuando se crea la publicación, el espacio pasa a cubierto y reutiliza el mismo evento del calendario." (`espacio-cubrir` copies `calendario_evento_id` to the publication.)
- S3. Publications store `calendario_evento_id` (editable with `pub-editar`).
- S4. `validar` warns about open slots close to their date without material, and about slots whose date has passed.
- S5. `calendario-listar` returns what should be in the calendar (open slots and dated publications, tentative or confirmed) and what must be closed, so the skill can sync deterministically.
- S6. "el calendario se configura por marca en `config/marca.yaml`. Se sugiere uno dedicado, "Redes · <marca>", pero lo decide la persona." Asked in `iniciar-marca`.
- S7. "Conector de Google Calendar." "La sincronización propone un lote (crear, mover o cerrar eventos) y lo aplica solo con aprobación. El calendario nunca manda sobre la ficha."
- S8. `planificador-semanal` creates slots for approved plan rows without publication; `preparar-publicacion` offers to cover the matching slot.
- S9. `redes.py` 0.5.0 with tests; plugin version bump and docs.

## Tasks

- T1 [S1-S5, S9] redes.py espacios + calendario-listar + tests. Route: inline (no writer reason). Status: done (RED 12 failing -> GREEN 86 OK; differential check vs base on validar, listar, pub-editar: identical).
- T2 [S6-S9] skills, config, docs, plugin version. Route: inline. Status: done (passive docs: structural readback; suite 86 OK; plugin.json parses).

## Log

- L1 (2026-12-13) "Sí, anótalas en Linear y arranca" — after agreeing: include tentative/planned content ("lo que programamos en la semana así no esté aun el contenido a subir como tal"), entity "espacio" in redes.py, calendar per brand "Por marca principalmente aunque eso lo decide el usuario".
- L2 Decisions recorded in Linear WEB-83 (status In Progress).
- L3 T1 commit 7c6a097. T2: references/calendario.md, iniciar-marca (calendario block, aviso_espacio_dias), planificador-semanal, preparar-publicacion, programar-y-sincronizar, docs, plugin 0.5.0. Engram mirror pending (ambiguous project 4thewords vs skill-redes-sociales). Next: real test with Google Calendar connector.
- L4 (2026-12-14) Real test with Google Calendar connector on a scratch brand: created 2 events (timed and all-day, America/Bogota), saved ids with `espacio-editar`, `calendario-listar` went from `crear` to `revisar`, moved a date and updated the event, deleted both. Not covered: `get_event` comparison and the `cerrar` path.
