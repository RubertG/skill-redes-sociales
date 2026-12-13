---
name: sincronizar-identidad
description: Lleva la identidad visual del proyecto a cada herramienta de diseño que la marca usa (Canva, Higgsfield u otra) y registra los ids para que toda pieza salga con la marca. Usar tras capturar la identidad, al cambiarla o al conectar una herramienta nueva.
---

# sincronizar-identidad

**Es opcional.** Solo aplica a las herramientas de diseño que la marca decidió usar (`herramientas` en `config/marca.yaml`); sin herramientas conectadas, la identidad se entrega por `marca/guia-visual.md` y `assets/`, y todo sigue funcionando. Cuando la marca sí usa una herramienta, esta skill deja la marca **presente en esa plataforma**. Fuente de verdad: `config/visual.json`. Lo que se logra por herramienta depende de lo que su conexión permite; este skill hace lo posible y dice con claridad qué debe hacer la persona.

Se llama desde la raíz de la marca. Estado actual: `python tools/redes.py visual-validar` (lista lo pendiente por plataforma).

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Reglas

- No gastes créditos ni dinero sin que la persona lo confirme. Cotiza antes (Higgsfield tiene herramientas de costo).
- No publiques nada desde estas herramientas.
- Guarda cada id con `python tools/redes.py visual-id PLATAFORMA RUTA VALOR` en cuanto exista, para que la próxima vez no se repita el trabajo.
- Si una conexión falla dos veces, detente y dilo.
- Los archivos viven en el equipo de la persona o en el workspace; el workspace puede no tener salida a internet. Si no puedes subir un archivo, no insistas: indica el paso manual.

## Canva

Lo que se puede y lo que no, según las herramientas conectadas:

| Elemento | Cómo |
|---|---|
| **Kit de marca** (colores, fuentes, logo del kit) | No hay herramienta para crearlo ni editarlo. La persona lo crea en Canva (Marca > Kit de marca) con los valores de `visual.json`. Tú le das el paso a paso con los valores y luego buscas el kit con `list-brand-kits` y lo registras: `visual-id canva brand_kit_id ID`. |
| **Logos en la biblioteca** | Con `create-upload-url` (subida de un solo uso por archivo) si tu entorno puede enviar el archivo. Si no puede, la persona los arrastra a Canva y tú los localizas. Registra cada uno: `visual-id canva logos.principal ID`. |
| **Plantillas de marca** | Cuando haya piezas recurrentes (portada de reel, post de evento), crea un diseño base con `create-design` usando el kit y publícalo como plantilla de marca con la persona. Registra: `visual-id canva plantillas.evento ID`. |

Comprobación: crea un diseño de prueba (por ejemplo un post sencillo) con `create-design` pasando `brand_kit_id` y mira el resultado: colores, fuente y logo deben coincidir con `visual.json`. Si no coinciden, dilo y no marques Canva como lista.

## Higgsfield

Las herramientas de Higgsfield no aceptan un "kit" cargado desde archivos. La marca se asegura así:

| Elemento | Cómo |
|---|---|
| **Logos y objetos de la marca** | Súbelos (`media_upload` con la URL firmada, o la persona usa el widget de subida si tu entorno no tiene red) y guárdalos como elementos reutilizables con `elements_create` (categoría prop; personaje para una mascota). Registra: `visual-id higgsfield elementos.principal ID`. |
| **Estilo de imagen** | Una frase corta de estilo y colores para anteponer a cada encargo. Sale de `visual-resumen`. Guárdala: `visual-id higgsfield estilo_prompt "..."`. |
| **Perfil de marca de Ads Studio** | Solo si la marca tiene sitio web público (se construye leyéndolo). Es opcional y la persona debe confirmar el sitio. |

Los modelos generativos no garantizan colores exactos ni logos legibles. Por eso un logo nunca se pide "generado": se pone encima después (en Canva o en el editor) y la pieza se revisa contra `visual.json` antes de aprobarse.

## Otras herramientas y el modo manual

- `otra`: documenta en `visual.json` qué se cargó y cómo; usa el mismo patrón (repo manda, ids guardados).
- **Manual (cada integrante edita lo suyo):** entrega `marca/guia-visual.md` y la carpeta `assets/`. Cada persona carga los logos y colores en su editor. La revisión contra la identidad la hace `crear-pieza` al recibir la pieza.

## Pasos

1. Corre `visual-validar` y lista lo pendiente.
2. Plataforma por plataforma, haz lo que la tabla permite; para lo manual, escribe el paso a paso con los valores exactos.
3. Prueba con una pieza pequeña por plataforma y compara con `visual.json`.
4. Vuelve a correr `visual-validar`: no debe quedar nada pendiente en las plataformas que la marca usa. Resume qué quedó listo, qué hizo la persona y qué falta.

## Relación con el resto del sistema

Si la marca usa una plataforma, `crear-pieza` solo trabaja en ella una vez sincronizada (`visual-resumen --plataforma X` falla si no está aprovisionada), para que no salgan piezas sin marca. Si la persona prefiere no sincronizar, esa plataforma simplemente no se usa desde Claude y se trabaja en modo manual.
