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
| `tools/instalar-skills.ps1` | Instala las skills en Claude Code (Windows): crea enlaces en `%USERPROFILE%\.claude\skills` |
| `deck/` | Reservada; la presentación explicativa vive como artefacto de Claude, no en el repo |
| `skills/iniciar-marca/scripts/redes.py` | CLI sin dependencias que escribe las fichas y aplica las reglas de estado. `iniciar-marca` lo copia a cada marca |
| `tests/` | Pruebas: `python3 -m unittest discover -s tests` |

## Instalación (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\instalar-skills.ps1
```

Crea un enlace por skill en `%USERPROFILE%\.claude\skills`, sin pisar lo que ya exista. Se puede repetir sin problema. Después hay que cerrar Claude Code y abrir una sesión nueva; al escribir `/` deben aparecer las 16 skills. Como son enlaces, un `git pull` actualiza las skills sin reinstalar.

## Skills

| Skill | Estado |
|---|---|
| `iniciar-marca` | Borrador listo |
| `registrar-clip`, `preparar-publicacion`, `programar-y-sincronizar` | Borrador listo, sin probar contra redes reales |
| investigar-nicho, proponer-ideas, historias | Parte creativa: investigar cuentas del nicho, proponer ideas y planear historias |
| identidad-visual, sincronizar-identidad, crear-pieza | Identidad visual en el repo, llevada a Canva y Higgsfield, y piezas siempre con marca |
| planificador-semanal, registrar-evento, registrar-metricas, responder-pendientes, campana, poda | Operación: plan de publicación, eventos, métricas, bandeja, pauta y limpieza |

## Reglas del repo

- Las skills no contienen datos de ninguna marca. Todo lo propio de una marca sale de la entrevista de `iniciar-marca` y vive en el repo de esa marca.
- Un repo por marca, para que los datos no se mezclen.
- Los videos no se versionan. Van a Drive.
