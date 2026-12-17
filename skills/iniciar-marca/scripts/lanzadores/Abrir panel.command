#!/bin/sh
# Abre el panel de planificacion de esta marca (macOS: doble clic; Linux: ejecutalo en la terminal).
# Cierra esta ventana para cerrar el panel.
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then PY=python3; else PY=python; fi
"$PY" tools/redes.py panel
