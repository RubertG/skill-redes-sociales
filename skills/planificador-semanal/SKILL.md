---
name: planificador-semanal
description: Arma el plan de publicaciones de los próximos días (por defecto 14) cruzando material disponible, eventos, ideas y ritmo mínimo. Usar el día de planificación o cuando la persona pida "qué publicamos".
---

# planificador-semanal

Reúne todo en un plan que la persona pueda aprobar de una vez. No publica ni programa: propone.

Se llama desde la raíz de la marca. Lee `config/plazos.yaml` (`dia_planificacion`, `horizonte_dias`, `minimo_publicaciones_semana`) y `config/marca.yaml` (redes y modo de cada una).

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Pasos

1. Estado actual:
   - `python tools/redes.py vencer` (devuelve a "propuesto" lo aprobado que caducó)
   - `python tools/redes.py validar`
   - `python tools/redes.py listar --json` (qué hay en cada estado y qué ya está programado)
   - `python tools/redes.py video-listar --sin-publicar`
   - `python tools/redes.py evento-listar --dias <horizonte>`
   - `python tools/redes.py espacio-listar --dias <horizonte>` (lo ya reservado en planes anteriores que sigue sin material)
   - `python tools/redes.py idea-listar` (las elegidas traen tipo, duración y qué grabar: úsalos para el formato del espacio y para estimar cuándo hay que grabar)
   - `python tools/redes.py consulta-resumen --semanas 4` (si hay consultas registradas)
2. Calcula el hueco: publicaciones ya programadas por semana frente al mínimo. Regla de conteo: cada publicación en cada red cuenta 1 (un video en 3 redes son 3), y las historias no cuentan para el mínimo. Marca los días sin nada.
3. Propón el plan, un día por línea: qué se publica, en qué red y formato, a qué hora y de dónde sale el material (video existente, idea por grabar, evento). Prioriza: primero lo ya aprobado, luego lo propuesto, luego material sin usar, luego ideas elegidas. Ten en cuenta los eventos (antes, durante y después) y la hora que mejor ha rendido, si hay métricas. Las historias las trabaja el skill `historias`.
4. Señala lo que falta: "para cumplir el mínimo faltan 2 videos; hay 1 idea elegida sin grabar. Conviene grabar X este fin de semana". Si faltan ideas, sugiere `proponer-ideas`; si pasó más de un mes sin investigar, `investigar-nicho` (deja semillas) y después `proponer-ideas` (las convierte en ideas).
5. Si algo del plan necesita crear publicaciones, hazlo con `registrar-clip` y `preparar-publicacion`; para lo que ya está aprobado, `programar-y-sincronizar`. Todo con la confirmación de la persona.
   Cada fila aprobada que todavía no tiene publicación (idea por grabar, video sin preparar, algo para un evento) queda reservada como espacio, para que se vea en el calendario aunque falte el contenido:
   ```
   python tools/redes.py espacio-nuevo --fecha 2026-12-12T18:00 --red instagram --formato video --titulo "Detrás del ensayo" --idea ID --evento ID
   ```
   No dupliques: si ya hay un espacio abierto para esa red y día, muévelo o edítalo con `espacio-editar`. Lo que sale del plan se cancela con `espacio-estado ID cancelado --motivo "..."`.
6. Guarda el plan en `planes/AAAA-MM-DD.md` (markdown libre) y resume en pocas líneas.
7. Si la marca tiene calendario (`calendario` en `config/marca.yaml`), ofrece llevar el plan al calendario con la sección Calendario de `programar-y-sincronizar`.

## Reglas

- Es una propuesta: la persona confirma el plan completo antes de crear o programar nada.
- No llenes el calendario por llenarlo: si el material no alcanza, di cuánto falta en vez de inventar relleno.
- Fechas con la zona horaria de `marca.yaml`.
