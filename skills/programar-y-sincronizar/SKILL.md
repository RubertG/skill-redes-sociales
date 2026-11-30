---
name: programar-y-sincronizar
description: Programa las publicaciones aprobadas según el modo de cada red (zernio, chrome o manual) y sincroniza el estado real con las fichas. Usar cuando hay publicaciones aprobadas o al revisar qué salió.
---

# programar-y-sincronizar

Lleva las publicaciones de `aprobado` a `programado` y de ahí a `publicado` o `fallido`. Cada red usa el modo definido en `config/marca.yaml`. Nada se publica sin que una persona dé el último clic.

## Antes de empezar

```
python tools/redes.py vencer          # devuelve a propuesto los aprobados vencidos
python tools/redes.py validar         # problemas y avisos
python tools/redes.py listar --estado aprobado
```

Si `validar` devuelve problemas, resuélvelos primero. Si hay avisos de programadas atrasadas, empieza por sincronizar.

## Programar, según el modo de cada red

### zernio
1. Lee el campo `mcp` de `config/marca.yaml` y comprueba que ese servidor esté conectado. Si no lo está, detente y dilo: nada se programa. Usa solo ese servidor, nunca otro de Zernio.
2. Herramientas que expone Zernio (verificadas en la conexión de la banda; si el servidor cambia, descúbrelas con `search_tools` y ejecútalas con `call_tool`):
   - Crear: `posts_create`, una llamada por red. Obligatorios: `content` y `platform`. Opcionales: `account_id` (solo si hay varias cuentas en esa red), `profile_id`, `is_draft`, `publish_now`, `schedule_minutes`, `media_urls` (texto, enlaces separados por comas) y `title` (obligatorio en YouTube).
   - Revisar antes de crear: `validate_post` y `validate_media`.
   - Subir un video propio: `media_generate_upload_link` y luego `media_check_upload_status`.
   - Consultar: `posts_list` (filtra por `draft`, `scheduled`, `published`, `failed`), `posts_get`, `posts_list_failed`.
   - Gestionar: `posts_update`, `posts_edit_post`, `posts_delete`, `posts_unpublish_post`, `posts_retry`, `posts_retry_all_failed`.
3. Peligro del valor por defecto: si `posts_create` no recibe `is_draft` ni `publish_now`, **programa la publicación para dentro de 60 minutos**. Por eso siempre se pasa de forma explícita una de dos: `is_draft=true`, o `publish_now=false` junto con `schedule_minutes`. Nunca dependas del valor por defecto.
4. Prohibido: `publish_now=true`, `posts_publish_now` y `posts_cross_post` en modo inmediato. Esta skill solo programa o deja borradores. No uses `posts_cross_post` hasta confirmar que acepta una hora programada.
5. Antes de crear: confirma que la cuenta de esa red esté conectada, sube el video con el enlace de subida si solo existe en el equipo, y pasa `validate_media` y `validate_post`. Para YouTube, usa el `titulo` de la ficha como `title`.
6. Programar. La hora es relativa:
   - `schedule_minutes` cuenta desde ahora. Calcula los minutos hasta `fecha_programada` (hora de Bogotá, a menos que `config/marca.yaml` diga otra zona). Deja siempre al menos 15 minutos de margen para poder cancelar con `posts_delete`.
   - Tras crear, lee la publicación con `posts_get` y comprueba que la hora programada sea la que se quería. Si no coincide, corrige con `posts_update` antes de seguir.
   - Si Zernio rechaza un valor grande de `schedule_minutes` (horizontes de 14 días son unos 20.000 minutos), no lo fuerces: programa solo lo que entre en la ventana que acepte y deja el resto en `aprobado` para la siguiente pasada. Anota el límite que descubras en `docs/pendientes.md`.
   - No hay un parámetro de aprobación obligatoria en `posts_create`. El control humano es la confirmación explícita de la lista antes de programar. Si la persona quiere un último clic, usa `is_draft=true` y que ella programe o publique desde Zernio.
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
1. Entrega el kit: caption, hashtags, fecha sugerida y la ruta o enlace del video.
2. Cuando la persona diga que subió y programó, registra: `pub-editar ID --fecha-programada FECHA` y `pub-estado ID programado`.

En los tres modos la ficha refleja lo que realmente ocurrió, nunca lo que se pretendía.

## Sincronizar

Para cada publicación en `programado`, compara con la realidad según su modo:

- zernio: consulta con `posts_list` (`scheduled`, `published`, `failed`) y `posts_get`. Para fallidas usa `posts_list_failed`; `posts_retry` solo con confirmación de la persona.
- chrome: lee el calendario nativo de la red.
- manual: pregunta a la persona.

Aplica solo lo confirmado:

- Publicada → `pub-editar ID --post-id ID_O_URL` y `pub-estado ID publicado`.
- Fallida → `pub-estado ID fallido --motivo "..."` y cuenta qué pasó y qué opciones hay (reintentar, cambiar de modo, corregir el video).
- Diferencias (fecha cambiada, eliminada desde el panel): reporta y pregunta. Nunca sobrescribas la ficha ni el programador en silencio. Quien programa manda sobre su fecha; la ficha manda hasta aprobado.

## Reglas

- Programar es una acción: confirma con la persona la lista antes de enviarla.
- Si un token vence o falla el inicio de sesión, detente y reporta. No intentes otras rutas.
- Pauta y gasto no se tocan aquí: eso es la skill de campañas.
- TikTok sin cuenta de empresa publica por la vía de app de desarrollador y sin bandeja de comentarios. Las historias solo existen en Instagram y Facebook.
