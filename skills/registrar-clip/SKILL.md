---
name: registrar-clip
description: Registra un video nuevo de la marca (ficha, música, origen, ubicación del archivo) y le pasa el chequeo de aptitud. Usar cuando la persona tiene un video listo o una idea de video por registrar.
---

# registrar-clip

Da de alta un video en el repo de la marca. No redacta captions ni programa: eso es `preparar-publicacion`.

Todas las fichas se escriben con `tools/redes.py`. Nunca edites `videos/` ni `publicaciones/` a mano.

## Pasos

1. Lee `config/marca.yaml`, `marca/aptitud.md` y `marca/nunca-se-publica.md`. Si faltan, pide correr `iniciar-marca` primero.
2. Pregunta lo mínimo, una cosa a la vez si algo falta:
   - Qué muestra el video (descripción corta).
   - Idea central: qué debería sentir o hacer quien lo vea.
   - Origen: grabado en un evento, ensayo, editado de material bruto, etc.
   - Evento asociado, si lo hay (id de `eventos/`).
   - Música: `propia`, `adaptacion`, `ajena` o `sin_musica`.
   - Dónde está el archivo.
3. Crea la ficha:
   ```
   python tools/redes.py video-nuevo --descripcion "..." --idea-central "..." --origen "..." --musica adaptacion [--evento ID] [--ruta-local RUTA]
   ```
   Guarda el id que devuelve.
4. Archivo:
   - Si Drive está conectado y el archivo es razonable en tamaño, ofrece subirlo por el MCP de Drive y guarda el enlace con la ficha. Si la persona prefiere, o el archivo es muy pesado, solo se guarda la ruta local y el enlace de Drive se resuelve después.
   - Nunca metas el video en Git (el `.gitignore` ya lo excluye).
5. Chequeo de aptitud: muestra la lista de `marca/aptitud.md` como casillas y pide confirmar una por una. Si la marca usa música, recuerda estos puntos sin dar asesoría legal: Meta bloquea promocionar Reels con música licenciada y YouTube puede reclamar composiciones. Si el video no pasa, no firmes. Anota por qué en la ficha y sugiere qué corregir.
6. Si pasa todo, firma:
   ```
   python tools/redes.py video-aptitud ID --firmar --nota "qué se revisó"
   ```
7. Cierra con el id corto del video y propone el siguiente paso: `preparar-publicacion`.

## Reglas

- Si algo coincide con `marca/nunca-se-publica.md`, detente y dilo claro. No firmes.
- La aptitud la firma la persona, no Claude: solo se firma cuando ella confirma cada punto.
