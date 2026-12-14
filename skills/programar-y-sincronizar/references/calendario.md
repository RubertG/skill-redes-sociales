# Calendario de la marca

Lleva al calendario lo planificado y lo programado, para verlo junto al resto de la agenda. Funciona con el conector de Google Calendar o, sin conector, con un archivo `.ics` (modo manual).

## Configuración

En `config/marca.yaml`:

```yaml
calendario: { proveedor: google, id: "", nombre: "Redes · <marca>" }   # "" o sin bloque: no se usa
calendario: { proveedor: ics }                                          # modo manual, sin conector
```

- Lo sugerido es un calendario dedicado por marca, pero lo decide la persona: puede usar su calendario principal (`id: primary`).
- El conector no crea calendarios. Si la persona quiere uno dedicado, pídele que lo cree en Google Calendar con ese nombre. Después búscalo con `list_calendars` y guarda su id.
- Si no hay bloque `calendario` o el conector no está disponible, dilo y sigue sin calendario. No es un error.

## Modo manual (.ics)

Con `proveedor: ics` (o si la persona no usa Google Calendar):

1. `python tools/redes.py calendario-ics` escribe `calendario/calendario.ics` con los mismos eventos que `calendario-listar` (`--dias` y `--salida` opcionales). No toca las fichas.
2. Dile a la persona que importe el archivo en su calendario (Google Calendar, Apple, Outlook). Cada evento lleva un id estable por ficha: al volver a importar el archivo nuevo se actualizan los eventos en vez de duplicarse.
3. Un `.ics` no borra nada. Si el script avisa de eventos que ya no corresponden, lístalos y pídele que los borre a mano. Aquí no hay `calendario_evento_id` que registrar.
4. No hace falta aprobación del lote: el archivo no cambia nada hasta que la persona lo importa.

## Qué va al calendario

`python tools/redes.py calendario-listar --json` (por defecto, los próximos 30 días y los últimos 7) devuelve:

- `eventos`: cada uno con `tipo` (`espacio` o `publicacion`), `id`, `fecha`, `todo_el_dia`, `estado`, `titulo`, `descripcion`, `calendario_evento_id` y `accion`.
  - `estado`: `tentativo` (espacio abierto o publicación sin programar), `confirmado` (programada) o `publicado`. El título ya lleva la marca: `(tentativo) `, nada o `✓ `.
  - `accion`: `crear` si todavía no tiene evento, `revisar` si ya lo tiene.
- `cerrar`: eventos que ya no corresponden (espacio cancelado o cubierto por una publicación que tiene su propio evento, publicación archivada o fallida).
- `zona`: la zona horaria de la marca. Úsala en cada evento.

Usa títulos y descripciones tal como vienen. Si `todo_el_dia` es falso, crea el evento de 30 minutos desde la hora indicada.

## Sincronizar

1. Arma el lote sin tocar nada:
   - `crear`: un evento nuevo por cada uno.
   - `revisar`: lee el evento con `get_event`. Si el título, la fecha o la descripción no coinciden con lo que devuelve el script, propón actualizarlo. Si el evento ya no existe, repórtalo y propón crearlo de nuevo.
   - `cerrar`: propón borrar el evento.
2. Muestra el lote completo en pocas líneas, por ejemplo: "Crear 3 (2 tentativos), mover 1 (del 10 al 12), cerrar 1 (espacio cancelado)". Espera el sí de la persona. Puede quitar elementos del lote.
3. Aplica solo lo aprobado y registra cada resultado en la ficha:
   ```
   python tools/redes.py espacio-editar ID --calendario-evento-id ID_DEL_EVENTO
   python tools/redes.py pub-editar ID --calendario-evento-id ID_DEL_EVENTO
   ```
   Después de borrar un evento, deja el campo vacío (`--calendario-evento-id ""`).
4. Si una llamada falla, detente, di qué quedó aplicado y qué no, y no repitas lo que ya se aplicó.

## Reglas

- El calendario nunca manda sobre la ficha. Si alguien movió o borró un evento a mano, repórtalo y pregunta. Si la persona quiere la fecha nueva, cámbiala en la ficha (`espacio-editar --fecha` o, si aún no está programada, `pub-editar --fecha-sugerida`). Si ya está programada, la fecha la manda el programador: sigue el flujo de reprogramar.
- Al cubrir un espacio con una publicación (`espacio-cubrir`), el evento pasa a la publicación y se reutiliza. No crees otro.
- Solo se tocan eventos cuyo id está en una ficha. Nunca crees, cambies ni borres otros eventos del calendario.
