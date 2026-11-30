# skill-redes-sociales

Conjunto de skills para Claude Code que gestionan las redes sociales de una marca (Instagram, TikTok, Facebook, YouTube). Claude propone y redacta; la persona aprueba, publica y gasta. Nada se publica ni se paga sin aprobación humana.

Primer caso de uso: la banda "tamakun y sus muchachos". Segundo caso (para probar reutilización): una agencia de alquiler de cabañas.

> Estado: en desarrollo. Repositorio privado.

## Contenido

| Ruta | Qué hay |
|---|---|
| `skills/` | Una carpeta por skill, cada una con su `SKILL.md` |
| `docs/diseno.md` | Decisiones de diseño, modelo de datos, estados y modos de publicación |
| `docs/pendientes.md` | Lo que falta construir y verificar |
| `deck/` | Presentación explicativa (por rehacer) |
| `tools/` | Herramientas de apoyo (`redes.py`, por escribir) |

## Skills

| Skill | Estado |
|---|---|
| `iniciar-marca` | Borrador listo |
| registrar-clip, preparar-publicacion, programar-y-sincronizar, planificador-semanal, historias, registrar-evento, registrar-metricas, responder-pendientes, campana, investigar-nicho, poda | Por escribir |

## Reglas del repo

- Las skills no contienen datos de ninguna marca. Todo lo propio de una marca sale de la entrevista de `iniciar-marca` y vive en el repo de esa marca.
- Un repo por marca, para que los datos no se mezclen.
- Los videos no se versionan. Van a Drive.
