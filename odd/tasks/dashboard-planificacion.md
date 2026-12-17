# dashboard-planificacion

Objective: local dashboard to see the content plan and move each piece between states (Linear WEB-81). Branch `rubertgonzalez5/web-81-dashboard-de-la-planificacion`.
Delivery: step by step; the checklist in WEB-81 is the source of progress and is updated as each step closes. Test runner: `python -m unittest discover -s tests`.

## Specs

- S1. One board, seven columns: Idea (idea nueva), Elegida (idea elegida), Grabada (video without publication, or publication in `entrada`), Propuesta, Aprobada, Programada, Publicada. Card shows type (reel, historia, imagen, carrusel) and network.
- S2. `redes.py` stays the only writer. The panel calls its functions; state rules (`TRANSICIONES`, `IDEA_TRANS`, `comprobar_entrada`) apply unchanged.
- S3. The board approves: approve, published-without-link and aptitude signature are done in the board by typing the usual phrase. Barrier kept by: panel starts only from an interactive terminal, session token printed only there (never on disk), required on every write.
- S4. Espacios included: calendar view with slots and dated publications.
- S5. Drag and drop; only allowed targets highlight; keyboard alternative "Mover a…".
- S6. Theme from `config/visual.json` with contrast check; neutral theme when missing.
- S7. Code split by responsibility (`panel.py`, `panel/` HTML/CSS/JS modules, no build step); standardized base components.

## Tasks

- T1 [S1, S2] `tablero(raiz)` unified read model + file versions + tests. Status: done.
- T2 [S3] `panel.py` server + `panel` subcommand (127.0.0.1, TTY start, token, Host check, safe static files) + tests. Status: done.
- T3 [S2, S3] move actions, web phrase confirmation (injectable confirmer), 409 on stale version + tests. Status: done.
- T4 [S6, S7] design system: tokens, brand theme, base components. Status: done.
- T5 [S1, S5] board UI. Status: done.
- T6 [S2, S3] step dialogs. Status: done.
- T7 [S4] calendar view. Status: done.
- T8 reload on external file changes. Status: done.
- T9 distribution (iniciar-marca copies panel), docs, version 0.9.0. Status: done.
- T10 real browser test on a scratch brand. Status: done (automated Chrome run + person's double-click test, 2026-12-17).
- T11 add ideas from the panel (+ button in Idea column), tests. Status: done (143 tests OK, Chrome check).

## Log

- L1 (2026-12-15) Research presented (Backlog.md, min-pmt, kanban-md, faru, Obsidian Bases, Postiz/Mixpost). Decisions: "Un solo tablero", "El tablero aprueba", espacios "Si, incluyamos", "Arrastrar, soltar", "Vamos con A". Brand colors per board. Decisions and checklist written to WEB-81 (In Progress).
- L2 (2026-12-15) "no debería ser necesario que yo realice la aprobación tanto en el dashboard como en el cloud" -> panel and terminal write the same ficha; panel polls a fingerprint every 2.5 s. Verified: approval via CLI moved the card in the open browser within 3.5 s. Skills now say either path is enough and to check `listar` before asking again.
- L3 "una manera rápida de poner a funcionar ese dashboard" -> `Abrir panel.cmd` / `Abrir panel.command` copied by iniciar-marca; fixed port 8740; key in URL fragment, kept in localStorage for the session.
- L4 Found: Windows NUL reports isatty() True; `panel` now requires stdin AND stdout TTY; pre-existing test `test_sin_terminal_no_firma_ni_aprueba` depended on the launcher's stdin, fixed with an explicit mock.
- L5 Suite 141 OK (27 new in test_panel.py). One unexplained ERROR in a single run, not reproduced in 18 reruns. Demo brand built with tools/marca-demo.py RUTA.
