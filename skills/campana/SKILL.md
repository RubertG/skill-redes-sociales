---
name: campana
description: "Prepara una campaña de promoción pagada para una publicación que ya funcionó: objetivo, público, presupuesto sugerido y pasos. La persona la activa y paga. Usar cuando quiera impulsar algo."
---

# campana

Propone y prepara. Nunca activa ni gasta. El dinero lo decide y lo mueve la persona.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Cuándo tiene sentido

Impulsar lo que ya funciona de forma orgánica (puntaje 3 o más según `registrar-metricas`), no para rescatar algo que nadie vio. Si no hay ninguna publicación que lo justifique, dilo y propón esperar.

## Pasos

1. Pregunta el objetivo (más consultas, más seguidores, llegar a un evento), el presupuesto máximo que está dispuesta a gastar y el plazo.
2. Elige la publicación candidata con `python tools/redes.py listar --estado publicado --json` y sus métricas, y confirma que cumple `nunca-se-publica.md` y los atributos de la marca.
3. Según el canal:
   - **Meta (Instagram y Facebook):** si hay MCP de Meta Ads conectado, úsalo solo para leer cuentas y rendimiento y para dejar la campaña como **borrador/pausada**. Si no lo hay, entrega la configuración para que la persona la cree en el Administrador de anuncios.
   - **TikTok:** el Administrador de anuncios exige, según su página oficial de presupuestos (verificada el 2026-11-30), más de 50 dólares por campaña y más de 20 por grupo de anuncios, por día. Para presupuestos pequeños, la opción es **Promocionar** dentro de la app de TikTok, que hace la persona a mano. Entrega los pasos.
4. Entrega la ficha de campaña en `campanas/AAAA-MM-DD-nombre.md`: objetivo, publicación, público (ubicación, edades, intereses derivados de `audiencia.md`), presupuesto total y diario, duración, qué medir y cuándo parar. Sin promesas de resultados.
5. Cuando la persona la active, anótalo en la ficha. Al terminar, registra el resultado con `registrar-metricas` marcando `impulsada=si`.

## Reglas

- Cero activaciones y cero gasto desde Claude: la persona da el último clic.
- Sin datos de pago en ningún archivo.
- Avisos de plataforma: categorías especiales (política, salud, finanzas) tienen reglas propias; si aplica, dilo y no sigas.
