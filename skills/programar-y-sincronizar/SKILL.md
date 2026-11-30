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
2. No dependas de nombres fijos de herramientas. Busca con `search_tools` lo que necesites (crear publicación, subir medio, listar publicaciones, listar cuentas) y ejecútalo con `call_tool`.
3. Confirma que la cuenta de la red esté conectada antes de enviar.
4. Crea la publicación con aprobación obligatoria (`requiresApproval: true`) y la fecha por red. La persona da el clic final aprobando en Zernio.
5. Con la respuesta:
   ```
   python tools/redes.py pub-editar ID --fecha-programada FECHA --programador-id ID_DE_ZERNIO
   ```
   Pasa a `programado` solo cuando Zernio la muestre como programada, no mientras espere la aprobación. Si queda pendiente, deja la publicación en `aprobado`, avisa "falta tu clic en Zernio" y el vencimiento sigue corriendo.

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

- zernio: consulta el estado en Zernio (publicada, fallida, reprogramada, eliminada).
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
