---
name: crear-pieza
description: Produce una pieza visual (imagen, carrusel, historia, portada, presentación) con la identidad de la marca, por la vía que la marca use (manual, Canva, Higgsfield), y la registra para su aprobación. Usar cuando haga falta material visual.
---

# crear-pieza

Hace o recibe piezas visuales respetando siempre la identidad de la marca. Toda pieza termina como un registro normal que pasa por la aprobación de la persona.

Se llama desde la raíz de la marca. Requiere `config/visual.json` (skill `identidad-visual`). Canva y Higgsfield son opcionales: si la marca las usa, deben estar sincronizadas (`sincronizar-identidad`); si no, la ruta es manual.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Reglas

- La persona aprueba cada pieza y cada gasto. Cotiza antes de generar con créditos (herramientas de costo de Higgsfield) y espera su confirmación del monto.
- Nada se publica desde estas herramientas. Se publica por el flujo normal (`preparar-publicacion`, `programar-y-sincronizar`).
- Con IA generativa: no recrear el parecido de personas reales (la banda, el equipo, clientes) sin su permiso expreso; los logos no se generan, se colocan; la pieza se marca como generada con IA para los avisos de etiquetado de las redes.
- Respeta `marca/nunca-se-publica.md` y los atributos de riesgo de la marca.

## Ruta

Lee `herramientas` en `config/marca.yaml`. Si hay varias, pregunta cuál conviene para esta pieza:

- **Manual:** la persona o su equipo hace la pieza. Entrégale el encargo (abajo) y `marca/guia-visual.md`. Recíbela por `registrar-clip` y revísala.
- **Canva:** `create-design` con `brand_kit_id` (de `visual-resumen --plataforma canva`), el formato correcto (por ejemplo "Instagram Post", "Presentation"; indica la orientación) y los logos como referencias. Si hay plantilla de marca para ese tipo de pieza, úsala con `create-design-from-brand-template`. Edita con las herramientas de edición de Canva. Para presentaciones, pasa un esquema aprobado.
- **Higgsfield:** imágenes o video con los elementos de marca y la frase de estilo de `visual-resumen --plataforma higgsfield`. Cotiza, confirma, genera. El logo y los textos se colocan después, nunca se piden generados.

## Pasos

1. Aclara qué se necesita: para qué sirve (publicación, historia, portada, presentación), en qué red y formato, con qué idea o evento (`idea-listar`, `evento-listar`).
2. Arma el encargo: `python tools/redes.py visual-resumen` más el texto de la pieza (en la voz de la marca) y lo que debe mostrar. Que sea concreto.
3. Produce por la ruta elegida. Genera pocas variantes (2 o 3), no decenas.
4. **Revisión de marca antes de mostrar como lista:** mira la pieza y compárala con `visual.json`: colores, tipografía, logo (variante, tamaño, espacio), estilo y lo que se pidió evitar. Lista lo que no cumple. En Canva, el skill `canva-brand-check` hace esta revisión sobre un diseño. No digas "cumple" si no pudiste ver la pieza.
   - **Si no puedes ver la imagen** (herramienta sin visión o archivo que no se abre): no la califiques. Di que no la viste y entrega una lista de comprobación tomada de `visual.json` (colores con su hex, tipografías, variante y espacio del logo, lo que se pidió evitar) para que la persona la marque mirando la pieza. Lo que sí se verifica sin ver: que el archivo exista, su tamaño en píxeles contra el formato de la red y que el texto que pediste esté en el caption. La pieza queda como "sin revisar" hasta que la persona confirme.
5. Presenta las variantes con tus observaciones. La persona elige o pide cambios.
6. Lo aprobado se descarga o exporta al equipo (`assets/piezas/` si es ligera; si es pesada, a Drive) y se registra con `registrar-clip`: descripción, `--ruta-local` o `--drive-url`, y los atributos de la marca. Guarda en el cuerpo de la ficha la herramienta usada, el enlace del diseño y si se generó con IA. Si la marca tiene el atributo de origen del material, márcalo como "generado con IA" cuando aplique.
7. Crea la publicación con el formato que corresponda (`--formato foto|carrusel|historia`) y sigue el flujo normal.

## Si algo falla

- Marca no sincronizada en esa plataforma: detente y ofrece `sincronizar-identidad`.
- La pieza no respeta la marca tras dos intentos: pásala a manual con el encargo y lo que falló.
- Sin permiso para exportar o descargar desde el entorno: entrega el enlace del diseño y pide a la persona que lo exporte a la carpeta.
