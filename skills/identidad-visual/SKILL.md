---
name: identidad-visual
description: Captura la identidad visual de una marca (logos, colores, tipografías, estilo de imagen) y la guarda en el proyecto como fuente de verdad. Usar al iniciar una marca, al traer una identidad hecha en otro lado (Canva u otra) o al cambiarla.
---

# identidad-visual

La identidad visual vive **en el repo de la marca**, no solo en Canva ni en Higgsfield. Desde ahí se entrega a cualquier herramienta (a mano, Canva, Higgsfield u otra). Esta skill la captura; `sincronizar-identidad` la lleva a cada plataforma.

Se llama desde la raíz de la marca. Escribe `config/visual.json` (lo leen las herramientas), `marca/guia-visual.md` (lo lee la gente) y guarda los archivos en `assets/`.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Qué se captura

- **Logos:** cada variante con su archivo y su uso (principal, versión para fondo oscuro, ícono cuadrado, versión de una sola tinta), con el tamaño mínimo y el espacio libre alrededor. Formatos: SVG o PNG con fondo transparente. Van en `assets/logos/`.
- **Colores:** nombre, código `#RRGGBB` y rol (principal, secundario, acento, fondo, texto).
- **Tipografías:** nombre y uso (títulos, texto). Anota la licencia. Los archivos de fuente pesados no van al repo: solo el nombre y dónde conseguirlas.
- **Estilo de imagen:** cómo se ven las fotos y las piezas de esta marca, en una descripción corta, y qué evitar.
- **Referencias:** 3 a 6 piezas que la persona considera "así somos" (`assets/referencias/`).

## Caminos para conseguirlo

Pregunta en palabras simples cuál aplica; son combinables:

1. **La persona entrega los archivos** (lo más fiable): logos, paleta y fuentes. Copia a `assets/`. Con archivos de imagen puedes mirarlos para describir el estilo y comprobar contraste y legibilidad.
2. **Ya está hecha en Canva:** busca el kit con las herramientas de Canva (`list-brand-kits`). Solo devuelven nombre y miniatura, **no los valores de colores ni fuentes**: pídele a la persona que te los dicte desde el kit, o que pegue una captura de la página del kit, y que exporte los logos para la carpeta. Registra el id del kit al sincronizar.
3. **La marca tiene sitio web:** puedes leerlo para proponer una paleta y un tono visual, siempre como borrador que la persona corrige. No lo presentes como verdad.
4. **No existe todavía:** se diseña con la persona (ver su `marca/identidad.md`), proponiendo 2 o 3 caminos; los logos nuevos los decide ella, y se pueden generar con las herramientas de diseño, siempre con su aprobación.

Nada de inventar valores: si falta un dato (un código de color, una fuente), pregúntalo o márcalo pendiente.

## Pasos

1. Lee `marca/identidad.md`, `voz.md` y `audiencia.md` para que el estilo concuerde.
2. Reúne los elementos por alguno de los caminos. Copia los archivos a `assets/logos/` y `assets/referencias/` con nombres claros en minúsculas.
3. Escribe `config/visual.json`:
   ```json
   {
     "colores": [{"nombre": "Rojo feria", "hex": "#C8102E", "rol": "principal"}],
     "fuentes": [{"nombre": "Bebas Neue", "uso": "títulos"}],
     "logos": [{"clave": "principal", "archivo": "assets/logos/principal.png", "uso": "fondo oscuro; mínimo 120 px"}],
     "estilo": {"descripcion": "...", "evitar": ["..."]},
     "plataformas": {"canva": {}, "higgsfield": {}}
   }
   ```
   En `plataformas` incluye solo las herramientas que la marca usa (`config/marca.yaml`, campo `herramientas`). `otra` sirve para cualquier otro servicio.
4. Escribe `marca/guia-visual.md`: la misma información en lenguaje de persona, con ejemplos de uso correcto e incorrecto, para quien diseñe a mano (cada integrante del equipo, un diseñador externo).
5. Valida: `python tools/redes.py visual-validar`. Corrige los problemas. Los pendientes por plataforma son esperados y los resuelve `sincronizar-identidad`.
6. Resume en pocas líneas: qué quedó, qué falta y que el siguiente paso es sincronizar con las herramientas.

## Reglas

- El repo manda: si algo cambia en Canva o Higgsfield, se actualiza aquí y se vuelve a sincronizar.
- Respeta derechos: solo logos y fuentes que la marca puede usar. Las fuentes de pago no se copian al repo.
- Las imágenes de personas reales (la banda, el equipo) en referencias requieren su permiso.
