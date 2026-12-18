---
name: programar-y-sincronizar
description: Programa las publicaciones aprobadas según el modo de cada red (zernio, chrome o manual), sincroniza el estado real con las fichas y lleva lo planificado al calendario de la marca. Usar cuando hay publicaciones aprobadas, al revisar qué salió o al actualizar el calendario.
---

# programar-y-sincronizar

Lleva las publicaciones de `aprobado` a `programado` y de ahí a `publicado` o `fallido`. Cada red usa el modo definido en `config/marca.yaml`. Nada se publica sin que una persona dé el último clic.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Antes de empezar

```
python tools/redes.py vencer          # devuelve a propuesto los aprobados vencidos
python tools/redes.py validar         # problemas y avisos
python tools/redes.py listar --estado aprobado
```

`validar` termina con error solo si hay problemas (reglas rotas): resuélvelos primero. Los avisos no son errores; si hay programadas atrasadas, empieza por sincronizar. Si hay que reprogramar algo ya programado, devuélvelo a `aprobado` con `pub-estado ID aprobado --motivo "..."` y vuelve a programar.

## Programar, según el modo de cada red

### zernio
1. Lee el campo `mcp` de `config/marca.yaml` y comprueba que ese servidor esté conectado. Si no lo está, detente y dilo: nada se programa. Usa solo ese servidor, nunca otro de Zernio.
2. Lee `references/zernio.md` (junto a este archivo) para las herramientas y los parámetros.
3. **Peligro del valor por defecto:** si `posts_create` no recibe `is_draft` ni `publish_now`, programa la publicación para dentro de 60 minutos. Por eso siempre se pasa de forma explícita una de dos: `is_draft=true`, o `publish_now=false` junto con `schedule_minutes`. Nunca dependas del valor por defecto.
4. **Prohibido:** `publish_now=true`, `posts_publish_now` y `posts_cross_post` en modo inmediato. Esta skill solo programa o deja borradores.
5. Antes de crear: confirma que la cuenta de esa red esté conectada, sube el video con el enlace de subida si solo existe en el equipo, y pasa `validate_media` y `validate_post`. Para YouTube, usa el `titulo` de la ficha como `title`.
6. Programa según `references/zernio.md` y verifica la hora con `posts_get`.
7. Con la respuesta:
   ```
   python tools/redes.py pub-editar ID --fecha-programada FECHA --programador-id ID_DE_ZERNIO
   python tools/redes.py pub-estado ID programado
   ```
   Si la publicación quedó en borrador, déjala en `aprobado` y avisa "falta tu clic en Zernio": el vencimiento sigue corriendo.

### chrome
1. Abre en el navegador de la persona (Claude in Chrome o el integrado, el que ella elija) el programador nativo de la red: Meta Business Suite para Instagram y Facebook, el cargador web de TikTok, YouTube Studio.
2. Sube el archivo, pega caption y hashtags y deja la fecha puesta.
3. Detente antes del clic final. La persona programa y confirma.
4. Cuando confirme: `pub-editar ID --fecha-programada FECHA` y `pub-estado ID programado`.
5. Si la interfaz cambió o algo no responde tras dos intentos, detente y pregunta; no insistas en bucle. Ofrece pasar esa red a modo manual.

### manual
1. Entrega el kit: caption, hashtags, fecha sugerida y la ruta o enlace del video. La persona publica o programa como prefiera: desde la app del celular, Meta Business Suite u otro. Lo que importa es que lo confirme.
2. Cuando diga que lo subió y programó, registra: `pub-editar ID --fecha-programada FECHA` y `pub-estado ID programado`.

En los tres modos la ficha refleja lo que realmente ocurrió, nunca lo que se pretendía.

## Sincronizar

Para cada publicación en `programado`, compara con la realidad según su modo:

- zernio: consulta con `posts_list` (`scheduled`, `published`, `failed`) y `posts_get`. Para fallidas usa `posts_list_failed`; `posts_retry` solo con confirmación de la persona.
- chrome: lee el calendario nativo de la red.
- manual: pregunta a la persona al abrir la sesión semanal y siempre antes de planificar la semana.

Aplica solo lo confirmado:

- Publicada → `pub-editar ID --post-id ID_O_URL` y `pub-estado ID publicado --fecha FECHA_REAL` (la fecha y hora en que salió, `AAAA-MM-DD` o `AAAA-MM-DDTHH:MM`; sin `--fecha` toma hoy). El script guarda la fecha real, la compara con la programada y avisa si salió antes o después: cuéntaselo a la persona. Si no hay enlace (por ejemplo en modo manual), pregúntale a la persona si ya salió y cuándo. Solo si confirma que sí, corre `pub-estado ID publicado --fecha FECHA_REAL --motivo "NOMBRE confirmó que salió" --por "NOMBRE" --via chat`: el script no acepta `publicado` sin enlace ni sin decir quién lo confirmó. También puede marcarla en el panel (arrastrar a Publicada y poner su nombre); basta con una de las vías.
- Fallida → `pub-estado ID fallido --motivo "..."` y cuenta qué pasó y qué opciones hay (reintentar, cambiar de modo, corregir el video).
- Diferencias (fecha cambiada, eliminada desde el panel): reporta y pregunta. Nunca sobrescribas la ficha ni el programador en silencio. Quien programa manda sobre su fecha; la ficha manda hasta aprobado.

## Avisos por WhatsApp

Opcional y apagado por defecto. Si `config/marca.yaml` tiene `whatsapp: { canal: ... }`, después de marcar publicaciones como `publicado` ofrece `python tools/redes.py aviso-publicadas --enviar`, que manda los enlaces de lo nuevo al WhatsApp de la persona y no repite lo ya avisado. Sin el bloque, no lo menciones salvo que la persona lo pida. Activación, canales y tareas programadas en `references/whatsapp.md`.

## Calendario

Si `config/marca.yaml` tiene un bloque `calendario` (`google` con conector, o `ics` para generar un archivo e importarlo a mano), después de programar o sincronizar ofrece llevar los cambios al calendario de la marca. También se puede pedir solo esto. Sigue `references/calendario.md` (junto a este archivo): `python tools/redes.py calendario-listar --json` dice qué debe estar y qué cerrar, la persona aprueba el lote y solo entonces se crean, cambian o borran eventos.

## Reglas

- Programar es una acción: confirma con la persona la lista antes de enviarla.
- Si un token vence o falla el inicio de sesión, detente y reporta. No intentes otras rutas.
- Pauta y gasto no se tocan aquí: eso es la skill de campañas.
- TikTok sin cuenta de empresa publica por la vía de app de desarrollador y sin bandeja de comentarios. Las historias solo existen en Instagram y Facebook.
