# aprobar-sin-terminal

Objective: approve, sign aptitude and mark published without a link from the chat or with one click in the panel, no phrase and no terminal (Linear WEB-93). Branch `rubertgonzalez5/web-93-aprobar-y-firmar-videos-sin-terminal`.
Delivery: step by step; the checklist in WEB-93 is the source of progress. Test runner: `python -m unittest discover -s tests`.

## Specs

- S1. Chat: Claude shows the summary and asks "¿Lo apruebo?"; only after an explicit yes from the person it runs the command. No phrase, no terminal.
- S2. Panel: "Aprobar" / "Firmar" / "Ya salió" with a confirmation dialog showing the summary; no typed phrase.
- S3. Trail: each approval, signature or "ya salió" records who (`--por NOMBRE`), via (chat, panel, terminal) and date in the card history.
- S4. Panel keeps the session token and 127.0.0.1 binding (protects against other web pages); the terminal requirement to open it is removed.
- S5. Terminal: the same command keeps working without asking for a phrase.

## Tasks

- T1 [S1-S5] Research current barrier and propose decisions. Route: inline. Status: done.
- T2 [S3, S5] `redes.py`: drop phrase and TTY check, require `--por`, record who/via; tests. Route: inline. Status: done.
- T3 [S2, S4] Panel: dialog buttons instead of phrase, open without terminal; tests. Route: inline. Status: done.
- T4 [S1] Skills `preparar-publicacion`, `registrar-clip`, `programar-y-sincronizar`. Route: inline. Status: done.
- T5 Docs, version 0.10.0, PR. Route: inline. Status: partial (commit 38e1272; push denied 403, PR pending).

## Log

- L1 (2026-12-17) "Creemos una nueva issue que sea para quitar el tener que ejecutar un script para aceptar o firmar videos, no quiero que sea tan complicado, que solo necesite mi aprobacion en el chat y/o que facilmente en el dashboard apruebe"
- L2 (2026-12-17) "Si, así como dices. Comencemos a solucionarlo"
- L3 Research: barrier lives in `redes.confirmar_persona` (TTY + phrase), `redes.con_frase` (panel), `cmd_panel` TTY check, `panel.py` phrase fields, `dialogo.js` `campoFrase`. Decisions written into WEB-93. Next: T2.
- L4 (2026-12-17) "Sigue con todo"
- L5 T2-T5 done: `confirmar_persona(por, que)` only requires `--por`; `--via chat|panel|terminal` recorded in history / `aptitud_via`; `panel` opens without TTY; panel dialogs ask only the name and show a summary; skills ask "¿Lo apruebo?" and run with `--via chat` only after an explicit yes; docs and version 0.10.0. Checks: `python -m unittest discover -s tests` 153 OK; `claude plugin validate .` passed; `node --check dialogo.js` OK. Tests were rewritten alongside the change, not observed RED first.
