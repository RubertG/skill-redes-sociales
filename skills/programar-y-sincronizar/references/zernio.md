# Zernio: herramientas y parámetros

Verificado contra una conexión real el 2026-11-30. Si el servidor cambia, descubre las herramientas con `search_tools` y ejecútalas con `call_tool`.

## Herramientas

- Crear: `posts_create`, una llamada por red. Obligatorios: `content` y `platform`. Opcionales: `account_id` (solo si hay varias cuentas en esa red), `profile_id`, `is_draft`, `publish_now`, `schedule_minutes`, `media_urls` (texto, enlaces separados por comas) y `title` (obligatorio en YouTube).
- Revisar antes de crear: `validate_post` y `validate_media`.
- Subir un video propio: `media_generate_upload_link` y luego `media_check_upload_status`.
- Consultar: `posts_list` (filtra por `draft`, `scheduled`, `published`, `failed`), `posts_get`, `posts_list_failed`.
- Gestionar: `posts_update`, `posts_edit_post`, `posts_delete`, `posts_unpublish_post`, `posts_retry`, `posts_retry_all_failed`.

## Programar

- `schedule_minutes` es relativo a ahora y vale 60 por defecto. Calcula los minutos hasta `fecha_programada` en la zona de `config/marca.yaml` (`zona`). Si la herramienta ofrece una fecha absoluta, úsala. Deja al menos 15 minutos de margen para poder cancelar con `posts_delete`.
- Tras crear, lee la publicación con `posts_get` y comprueba que la hora programada sea la que se quería. Si no coincide, corrige con `posts_update` antes de seguir.
- Si Zernio rechaza un valor grande de `schedule_minutes` (14 días son unos 20.000 minutos), no lo fuerces: programa solo lo que entre en la ventana que acepte y deja el resto en `aprobado` para la siguiente pasada. Anota el límite que descubras en `CLAUDE.md` de la marca, para no volver a probarlo, y avisa a la persona para que lo pase al repo de las skills.
- No hay un parámetro de aprobación obligatoria en `posts_create`. El control humano es la confirmación explícita de la lista antes de programar. Si la persona quiere un último clic, usa `is_draft=true` y que ella programe o publique desde Zernio.

## Sincronizar

- `posts_list` con `scheduled`, `published` o `failed` y `posts_get` para el detalle. Para fallidas, `posts_list_failed`. `posts_retry` solo con confirmación de la persona.
