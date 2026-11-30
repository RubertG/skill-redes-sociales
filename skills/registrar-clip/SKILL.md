---
name: registrar-clip
description: Registra un video nuevo de la marca (ficha, atributos propios de la marca, origen, ubicación del archivo) y le pasa el chequeo de aptitud. Usar cuando la persona tiene un video listo o una idea de video por registrar.
---

# registrar-clip

Da de alta un video en el repo de la marca. No redacta captions ni programa: eso es `preparar-publicacion`.

Todas las fichas se escriben con `tools/redes.py`. Nunca edites `videos/` ni `publicaciones/` a mano.

Nada de esta skill es específico de un tipo de marca. Lo que se pregunta del video (música, permisos de personas, datos verificados, lo que sea) sale de `config/atributos.json`, que define cada marca en `iniciar-marca`.

## Pasos

1. Lee `config/marca.yaml`, `config/atributos.json`, `marca/aptitud.md` y `marca/nunca-se-publica.md`. Si faltan, pide correr `iniciar-marca` primero. Para ver los atributos de la marca: `python tools/redes.py atributos`.
2. Pregunta lo básico, una cosa a la vez si algo falta:
   - Qué muestra el video (descripción corta).
   - Idea central: qué debería sentir o hacer quien lo vea.
   - Origen: cómo se obtuvo (grabado en un evento, ensayo, visita, editado de material bruto, etc.).
   - Evento o compromiso asociado, si el módulo está activo (id de `eventos/`).
   - Dónde está el archivo.
3. Pregunta cada atributo definido en `config/atributos.json`, con su texto de pregunta y sus opciones. Los obligatorios no se saltan. Si la marca no define ninguno, no preguntes nada más.
4. Crea la ficha, con un `--attr` por atributo:
   ```
   python tools/redes.py video-nuevo --descripcion "..." --idea-central "..." --origen "..." --attr clave=valor [--evento ID] [--ruta-local RUTA]
   ```
   Guarda el id que devuelve. Si el script imprime un aviso por la opción elegida, muéstraselo a la persona tal cual.
5. Archivo:
   - Si Drive está conectado y el archivo es razonable en tamaño, ofrece subirlo por el MCP de Drive y guarda el enlace con la ficha. Si la persona prefiere, o es muy pesado, solo se guarda la ruta local y el enlace de Drive se resuelve después.
   - Nunca metas el video en Git (el `.gitignore` ya lo excluye).
6. Chequeo de aptitud: muestra la lista de `marca/aptitud.md` como casillas y pide confirmar una por una. Si el video no pasa, no firmes: anota por qué en la ficha y sugiere qué corregir.
7. Si pasa todo, firma:
   ```
   python tools/redes.py video-aptitud ID --firmar --nota "qué se revisó"
   ```
8. Cierra con el id corto del video y propone el siguiente paso: `preparar-publicacion`.

## Reglas

- Si algo coincide con `marca/nunca-se-publica.md`, detente y dilo claro. No firmes.
- La aptitud la firma la persona, no Claude: solo se firma cuando ella confirma cada punto.
- No des por sentado qué riesgos tiene una marca: solo los que la marca definió.
