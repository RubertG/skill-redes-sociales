---
name: proponer-ideas
description: Propone ideas concretas de videos, fotos o historias para la marca a partir de sus pilares, próximos eventos, lo que ya funcionó y lo que falta. Usar cuando la persona no sabe qué publicar o al planificar el contenido.
---

# proponer-ideas

Convierte el contexto de la marca en propuestas específicas, listas para grabar. Se apoya en lo que ya se sabe: no inventa de cero ni repite lo reciente.

Se llama desde la raíz de la marca. Las ideas se guardan con `python tools/redes.py idea-nueva`.

## Qué mirar antes de proponer

1. `marca/pilares.md`, `voz.md`, `audiencia.md`, `kpi.md`, `nunca-se-publica.md` y `config/atributos.json`.
2. Lo que viene: `python tools/redes.py evento-listar --dias 21`.
3. Lo que ya hay: `idea-listar --todas` (para no repetir títulos), `video-listar --sin-publicar` (material sin usar) y `listar` (qué se publicó y cuándo).
4. Lo que funcionó: `referencias/ganchos.md` y las métricas de `listar --estado publicado --json`. Cuenta solo lo confirmado como confirmado.
5. Huecos: pilares sin aparecer en los últimos 30 días, días del horizonte sin nada programado, y ritmo frente al mínimo semanal de `config/plazos.yaml`.

## Cómo proponer

Pregunta una sola cosa si hace falta: restricciones de hoy (tiempo, qué se puede grabar, ánimo). No hagas un cuestionario.

Entrega las propuestas que el contexto justifique (por lo general entre 3 y 8, sin tope fijo; no rellenes), mezclando formatos y **ordenadas de mayor a menor respaldo**: primero las apoyadas en evidencia propia o en un evento cercano, luego las que dependen de una referencia o de una corazonada. Cada una con:

- **Título** corto.
- **Formato y duración:** video, foto, carrusel o historia.
- **Gancho:** qué pasa en los primeros 3 segundos, escrito de forma concreta.
- **Pasos:** 3 a 5 momentos del video, qué se ve y qué se dice.
- **Qué hay que grabar:** dónde, con quién, qué elementos, en cuánto tiempo.
- **Pilar y por qué ahora:** el evento, el hueco o la señal que la justifica.
- **Riesgos:** qué atributos de la marca va a tocar (permisos, música, datos, etc.).
- **Origen:** de dónde viene (pilar, evento, referencia con enlace, material existente).

Calidad: lo genérico no sirve. "Haz un detrás de cámaras" no es una idea; "graba los 20 segundos antes de salir al escenario, con el cantante diciendo qué le da miedo" sí. Incluye siempre una o dos propuestas más arriesgadas y márcalas. El orden es una sugerencia: la persona elige qué grabar y qué gancho usar, y puede pedir más, variaciones de un gancho o una tanda totalmente creativa tuya; en ese caso invéntalas con libertad y di que son ocurrencias tuyas, sin respaldo de datos. Se afinan conversando. Respeta la voz de la marca y `nunca-se-publica.md`. No propongas nada que dependa de algo que la marca no puede hacer.

## Después

1. La persona elige. Cada elegida: `idea-nueva --titulo ... --formato ... --origen propia|evento|nicho --pilar ... --resumen "gancho y pasos"`, y luego `idea-estado ID elegida`. Si el tope de ideas vivas está lleno, no fuerces: propón qué descartar o convertir antes.
2. Las descartadas no se guardan; si la persona quiere recordarlas, guárdalas y márcalas `descartada`.
3. Cuando el video esté grabado: `registrar-clip`, y al crear la ficha del video, `idea-estado ID convertida --video ID_DEL_VIDEO`.

## Reglas

- Propones, la persona decide qué se graba.
- Si una propuesta depende de una tendencia o de un dato externo, verifícalo antes de afirmarlo y cita la fuente.
- Si no hay suficiente contexto (sin pilares, sin audiencia), dilo y propón correr primero `iniciar-marca` o `investigar-nicho`.
