# skill-redes-sociales

Plugin de Claude Code (`redes-sociales`, marketplace `rubertg-redes`) con 16 skills que gestionan las redes sociales de una marca (Instagram, TikTok, Facebook, YouTube). Claude propone y redacta; la persona aprueba, publica y gasta. Nada se publica ni se paga sin aprobación humana.

Primer caso de uso: la banda "tamakun y sus muchachos". Segundo caso (para probar reutilización): una agencia de alquiler de cabañas.

> Estado: en desarrollo. Repositorio público con licencia MIT.

## Contenido

| Ruta | Qué hay |
|---|---|
| `skills/` | Una carpeta por skill, cada una con su `SKILL.md` |
| `docs/diseno.md` | Decisiones de diseño, modelo de datos, estados y modos de publicación |
| `.claude-plugin/` | `plugin.json` (el plugin) y `marketplace.json` (el catálogo que se agrega con `/plugin marketplace add`) |
| `docs/instalar-y-usar.md` | Instalación, actualización y paso a paso para iniciar una marca |
| `tools/instalar-skills.ps1` | Solo para desarrollo: enlaza las skills en `%USERPROFILE%\.claude\skills` (Windows) |
| `deck/` | Reservada; la presentación explicativa vive como artefacto de Claude, no en el repo |
| `skills/iniciar-marca/scripts/redes.py` | CLI sin dependencias que escribe las fichas y aplica las reglas de estado. `iniciar-marca` lo copia a cada marca |
| `skills/iniciar-marca/scripts/panel.py`, `panel-web/`, `lanzadores/` | Panel local de la planificación (tablero y calendario) y su acceso de doble clic. Ver [docs/instalar-y-usar.md](docs/instalar-y-usar.md#panel-de-la-planificación) |
| `tools/marca-demo.py` | Solo para desarrollo: crea una marca ficticia con datos de ejemplo para probar el panel |
| `tests/` | Pruebas: `python3 -m unittest discover -s tests` |
| `LICENSE`, `DISCLAIMER.md`, `SECURITY.md` | Licencia MIT, avisos legales y cómo reportar problemas de seguridad |

## Instalación

Dentro de Claude Code (requiere git y Python 3):

```
/plugin marketplace add RubertG/skill-redes-sociales
/plugin install redes-sociales@rubertg-redes
```

Las skills se invocan con prefijo, por ejemplo `/redes-sociales:iniciar-marca`. Requisitos, actualización, desinstalación y el paso a paso para iniciar una marca: [docs/instalar-y-usar.md](docs/instalar-y-usar.md).

### Desarrollo (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\instalar-skills.ps1
```

Crea enlaces en `%USERPROFILE%\.claude\skills` hacia este repo, así los cambios se ven al instante (sin prefijo). No lo combines con el plugin instalado o verás las skills duplicadas.

## Skills

| Skill | Estado |
|---|---|
| `iniciar-marca` | Borrador listo |
| `registrar-clip`, `preparar-publicacion`, `programar-y-sincronizar` | Borrador listo, sin probar contra redes reales |
| investigar-nicho, proponer-ideas, historias | Parte creativa: investigar cuentas del nicho, proponer ideas y planear historias |
| identidad-visual, sincronizar-identidad, crear-pieza | Identidad visual en el repo, llevada a Canva y Higgsfield, y piezas siempre con marca |
| planificador-semanal, registrar-evento, registrar-metricas, responder-pendientes, campana, poda | Operación: plan de publicación, eventos, métricas, bandeja, pauta y limpieza |

Lectura opcional con **Composio** (Instagram, Facebook páginas, YouTube con Shorts): `registrar-metricas` y `responder-pendientes` leen cifras, comentarios y mensajes sin copiarlos a mano. Solo lectura; publicar sigue por el modo de cada cuenta. Ver `skills/registrar-metricas/references/composio.md`.

## Reglas del repo

- Las skills no contienen datos de ninguna marca. Todo lo propio de una marca sale de la entrevista de `iniciar-marca` y vive en el repo de esa marca.
- Un repo por marca, para que los datos no se mezclen.
- Los videos no se versionan. Van a Drive.
- Nunca subas tokens, contraseñas ni datos personales de seguidores a este repo: es público.

## Licencia y avisos

- Licencia: [MIT](LICENSE). Puedes usar, copiar, modificar y distribuir el contenido libremente, conservando el aviso de copyright.
- Avisos legales y de responsabilidad: [DISCLAIMER.md](DISCLAIMER.md). El proyecto no está afiliado a Anthropic ni a las plataformas o herramientas que menciona.
- Seguridad: [SECURITY.md](SECURITY.md).
