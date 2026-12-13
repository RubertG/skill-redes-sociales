---
name: registrar-evento
description: Anota un evento, ensayo, lanzamiento o fecha importante de la marca para que el contenido se planifique alrededor. Usar cuando la persona mencione algo que va a pasar.
---

# registrar-evento

Guarda eventos para que `planificador-semanal`, `historias` y `proponer-ideas` los tengan en cuenta.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Pasos

1. Recoge lo mínimo: nombre, fecha (con hora si la hay), lugar y para qué sirve el contenido (anunciar, cubrir, recordar). Si falta la fecha, pregúntala; las demás cosas son opcionales.
2. Registra:
   ```
   python tools/redes.py evento-nuevo --titulo "..." --fecha AAAA-MM-DD[THH:MM] --tipo concierto --lugar "..." --nota "..."
   ```
   `--tipo` es libre y lo define la marca (concierto, ensayo, temporada alta, lanzamiento...).
3. Confirma con `python tools/redes.py evento-listar --dias 30` y ofrece planear contenido alrededor (`historias`, `proponer-ideas`).
4. Si se cancela: `python tools/redes.py evento-estado ID cancelado`. Nunca borres la ficha.
5. Si el evento tiene material propio (afiche, fotos), regístralo como clip con `--evento ID` en `registrar-clip`.

## Reglas

- No inventes fechas ni lugares. Si la persona no está segura, anótalo en `--nota`.
