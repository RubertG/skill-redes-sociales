---
name: registrar-metricas
description: Guarda las métricas de lo ya publicado, calcula qué superó lo normal de la cuenta y actualiza los aprendizajes y los ganchos confirmados. Usar una o dos veces por semana o cuando la persona traiga cifras.
---

# registrar-metricas

Convierte cifras en aprendizaje. Sin esto el resto del kit no mejora.

Se llama desde la raíz de la marca.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Pasos

1. Lista lo publicado sin medir o con métricas viejas: `python tools/redes.py listar --estado publicado --json`. Mide cada publicación tras 3 a 7 días, no antes, porque el primer día no dice nada.
2. Consigue las cifras:
   - Lectura `composio` en esa red (campo `lectura` de `config/marca.yaml`): usa solo herramientas de lectura del MCP de Composio de la marca (`mcp_lectura`), según `references/composio.md`. En Instagram: `GET_IG_USER_MEDIA` para ubicar la publicación y su post_id, `GET_IG_MEDIA_INSIGHTS` para sus cifras, `GET_USER_INSIGHTS` para la cuenta y `GET_IG_USER_STORIES` para historias activas (solo duran 24 h). En Facebook y YouTube (incluye Shorts), las equivalentes de lectura que encuentres al buscar. **Muestra a la persona lo leído (publicación, cifras) antes de guardarlo.** Si falta el post_id en la ficha y la persona lo confirma, regístralo con `pub-editar`.
   - Modo zernio: las herramientas de analítica del MCP de la marca (descúbrelas con `search_tools`).
   - Otros modos: la persona las pega o muestra una captura, o se leen en el navegador desde la cuenta de la marca (solo lectura, nunca iniciar sesión por ella).
   Si no se puede ver una cifra, deja "sin dato".
3. Guárdalas:
   ```
   python tools/redes.py pub-metricas ID --set vistas=N --set me_gusta=N --set comentarios=N --set compartidos=N --set guardados=N
   ```
   Usa solo las claves que la red entrega.
4. Calcula el puntaje atípico frente a las últimas 10 o 12 publicaciones propias de esa red:
   ```
   python tools/redes.py puntaje --vistas V --historial v1,v2,... --interacciones I --historial-interacciones i1,i2,...
   ```
   Si la marca es nueva y no tiene historial propio (menos de 3 publicaciones), no lo fuerces: acumula más antes de sacar conclusiones, y pide a la persona que pegue las vistas de sus últimas publicaciones si ya tenía la cuenta. Guarda la mediana de cada red en `referencias/linea-base.csv` con el nombre de la propia cuenta. Un veredicto "dudoso" significa muchas vistas con poca interacción: no lo cuentes como acierto.
5. Consultas: si la persona recibió mensajes o llamadas a raíz de algo, anótalo con `python tools/redes.py consulta-registrar --canal ... --tipo ... --origen "..." --publicacion ID`. Ese es el KPI real de la marca; las vistas son señal de apoyo.
6. Aprendizajes: escribe en `seguimiento/aprendizajes.md` (máximo `topes.aprendizajes`, por defecto 10) lo que se ve con evidencia. Un aprendizaje lleva qué pasó, con qué publicaciones (ids) y cuánto. Con una sola publicación es una pista, no una regla: márcalo así y no lo conviertas en gancho confirmado. Si el tope está lleno, fusiona o quita los más flojos.
7. Ganchos: un gancho de `referencias/ganchos.md` pasa de hipótesis a confirmado solo si **dos** publicaciones propias que lo usaron tienen puntaje 3 o más (con una, queda como "pista"). Si falla dos veces con puntaje menor a 1, déjalo descartado.
8. Resume en pocas líneas: qué rindió, qué no, qué probar, y cuántas consultas llegaron.

## Reglas

- Cifras solo de fuente verificable. No estimes ni redondees a favor.
- Con Composio, nada que escriba (publicar, comentar, borrar, DM, marcar como leído…) sin aprobación explícita de esa acción concreta. Ver `references/composio.md`.
- Una publicación pagada o impulsada se marca (`--set impulsada=si`) y no cuenta para el historial orgánico.
