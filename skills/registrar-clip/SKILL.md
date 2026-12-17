---
name: registrar-clip
description: Registra un video nuevo de la marca (ficha, atributos propios de la marca, origen, ubicación del archivo) y le pasa el chequeo de aptitud. Usar cuando la persona tiene un video listo o una idea de video por registrar.
---

# registrar-clip

Da de alta un video en el repo de la marca. No redacta captions ni programa: eso es `preparar-publicacion`.

Todas las fichas se escriben con `tools/redes.py`, llamado desde la raíz de la marca. Nunca edites `videos/` ni `publicaciones/` a mano.

Nada de esta skill es específico de un tipo de marca. Lo que se pregunta del video (música, permisos de personas, datos verificados, lo que sea) sale de `config/atributos.json`, que se definió en `iniciar-marca`. Habla en lenguaje llano y no pidas a la persona nombres técnicos.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Pasos

1. Lee `config/marca.yaml`, `config/atributos.json`, `marca/aptitud.md` y `marca/nunca-se-publica.md`. Si faltan, pide correr `iniciar-marca` primero. Para ver los atributos: `python tools/redes.py atributos`.
2. Pregunta lo básico, una cosa a la vez si algo falta:
   - Qué muestra el video (descripción corta).
   - Idea central: qué debería sentir o hacer quien lo vea.
   - Origen: cómo se obtuvo (grabado en una visita, un evento, una sesión, editado de material bruto…).
   - Fecha o evento asociado, solo si la marca activó ese módulo.
   - Dónde está el archivo.
3. Pregunta cada atributo definido, con su texto y sus opciones. Los obligatorios no se saltan. Si la marca no define ninguno, `video-nuevo` funciona sin `--attr` y no preguntes nada más.
4. Crea la ficha con un `--attr` por atributo, capturando también los mensajes de error (`2>&1`) porque los avisos salen por ahí:
   ```
   python tools/redes.py video-nuevo --descripcion "..." --idea-central "..." --origen "..." --attr clave=valor [--evento ID] [--ruta-local RUTA] 2>&1
   ```
   La primera línea es el id del video. Si hay un aviso por la opción elegida, muéstraselo a la persona tal cual.
5. Si una opción elegida bloquea (la marca la puso en `bloquea`), el video no se puede firmar. Explica qué cambiaría el valor (por ejemplo, conseguir el permiso por escrito) y, cuando lo tenga, actualiza con `python tools/redes.py video-atributo ID --attr clave=valor`. Cambiar un atributo reabre la aptitud y hay que firmarla de nuevo.
6. Archivo:
   - Si Drive está conectado y el archivo es razonable en tamaño, ofrece subirlo por el MCP de Drive y guarda el enlace en la ficha. Si no está conectado, la persona no quiere, o es muy pesado, solo se guarda la ruta local.
   - Nunca metas el video en Git (el `.gitignore` ya lo excluye).
7. Chequeo de aptitud: pide confirmar una por una solo las casillas de `marca/aptitud.md`. No repitas como casilla lo que ya respondió como atributo. Si algo no pasa, no firmes: anota por qué en la ficha y sugiere qué corregir.
8. Si pasa todo, la firma la decide la persona, en el chat. Si `video-listar` ya la muestra firmada, no la pidas de nuevo. Si no, resúmele lo revisado (qué video, los atributos y las casillas que pasaron) y pregúntale "¿Firmo que este video se puede publicar?". Solo si responde que sí de forma clara, corre:
   ```
   python tools/redes.py video-aptitud ID --firmar --por "NOMBRE" --via chat --nota "qué se revisó"
   ```
   `NOMBRE` es la persona dueña de la marca que te dio el sí. Nunca firmes sin ese sí ni por tu cuenta; si la respuesta es dudosa, pregunta de nuevo.
   También puede firmar en el panel (ficha del video, «Firmar aptitud»). Basta con una de las vías.
   Para retirar la firma: `video-aptitud ID` sin `--firmar`.
9. Corregir datos: si después cambia la descripción, la idea central, el origen, la ruta del archivo, el enlace de Drive o el evento, edita la ficha existente; nunca crees otra:
   ```
   python tools/redes.py video-editar ID [--descripcion "..."] [--idea-central "..."] [--origen "..."] [--ruta-local RUTA] [--drive-url URL] [--evento ID]
   ```
   Queda anotado en el historial de la ficha y no reabre la aptitud (son datos internos). Solo cambiar un atributo con `video-atributo` la reabre. En el panel es «Editar video» en la ficha del video.
10. Cierra con el id corto del video (los primeros 8 caracteres) y propone el siguiente paso: `preparar-publicacion`.

## Reglas

- Si algo coincide con `marca/nunca-se-publica.md`, detente y dilo claro. No firmes.
- La aptitud la firma la persona: solo se firma cuando ella confirma, y queda su nombre en la ficha.
- No des por sentado qué riesgos tiene una marca: solo los que la marca definió.
