# Instalar y usar el plugin `redes-sociales`

Este repo es a la vez un **marketplace** (`rubertg-redes`) y un **plugin** de Claude Code (`redes-sociales`) con 16 skills. Solo funciona en Claude Code.

## Requisitos

- Claude Code actualizado.
- git y Python 3 en el equipo (las skills corren `python tools/redes.py` en la carpeta de cada marca; en Windows puede ser `py -3 tools/redes.py` si `python` no existe).
- Acceso a internet para clonar el repo público `RubertG/skill-redes-sociales` (no hace falta cuenta ni credenciales de GitHub).

## Instalar

Dentro de una sesión de Claude Code:

```
/plugin marketplace add RubertG/skill-redes-sociales
/plugin install redes-sociales@rubertg-redes
```

O desde la terminal:

```
claude plugin marketplace add RubertG/skill-redes-sociales
claude plugin install redes-sociales@rubertg-redes
```

Abre una sesión nueva (o corre `/reload-plugins`). Al escribir `/redes-sociales:` deben aparecer las 16 skills.

## Cómo se invocan

Las skills de un plugin llevan el prefijo del plugin: `/redes-sociales:iniciar-marca`, `/redes-sociales:registrar-clip`, etc. No hace falta escribir el comando: si le pides a Claude "registremos este clip", carga la skill solo.

## Actualizar

Cuando RubertG publique una versión nueva:

```
/plugin marketplace update rubertg-redes
```

O activa la actualización automática en `/plugin` → **Marketplaces** → `rubertg-redes`.

Si la versión nueva trae un `redes.py` más reciente, pídele a Claude en la carpeta de tu marca: "actualiza redes.py de esta marca". La skill `iniciar-marca` compara versiones y copia la nueva si aceptas.

## Desinstalar

```
/plugin uninstall redes-sociales@rubertg-redes
/plugin marketplace remove rubertg-redes
```

Quitar el marketplace también desinstala sus plugins. Las carpetas de tus marcas no se tocan.

## Panel de la planificación

Un tablero en el navegador para ver todo lo planificado y moverlo entre estados: Idea, Elegida, Grabada, Propuesta, Aprobada, Programada y Publicada, más un calendario con los espacios y las fechas.

- **Abrirlo:** doble clic en **Abrir panel** en la carpeta de la marca (`Abrir panel.cmd` en Windows, `Abrir panel.command` en macOS), o `python tools/redes.py panel` en tu terminal, o pídele a Claude que te lo abra. Se abre el navegador (y, con el doble clic, una ventana negra). Para cerrarlo, cierra esa ventana o pídeselo a Claude.
- **Volver a entrar:** después de reiniciar el equipo o cerrar sesión, repite el doble clic: el panel no queda corriendo solo. Mientras la ventana siga abierta, `http://127.0.0.1:8740` funciona en el mismo navegador.
- **Por qué hay una llave:** al abrirse, el panel crea una llave de sesión que solo aparece en esa ventana y viaja en el enlace. Sin ella no se puede leer ni cambiar nada, así otras páginas abiertas en el navegador no pueden tocar tus fichas.
- **Aprobar una sola vez:** aprueba con un clic en el panel o diciéndole a Claude que sí en el chat (te muestra el resumen y pregunta "¿Lo apruebo?" antes), donde prefieras. Nada se aprueba sin tu sí, y queda anotado quién aprobó y por dónde. Las vías escriben la misma ficha y el panel muestra el cambio en unos segundos; no hace falta repetirlo en el otro lado.
- **Agregar ideas:** botón **+** en la columna Idea. Pide título y, si los tienes, tipo, de qué trata y gancho; respeta el tope de ideas vivas. Las ideas que agregue Claude también aparecen solas en unos segundos, sin recargar.
- **Corregir un video:** en la ficha de un video de la columna Grabada, «Editar video» cambia descripción, idea central, origen, ruta y enlace de Drive sin quitar la aptitud firmada. Desde Claude es `video-editar`.
- **Colores:** toma los de `config/visual.json` (skill `identidad-visual`); sin ese archivo usa un tema neutro.

## Paso a paso: iniciar una marca nueva

1. **Crea la carpeta de la marca**, fuera de este repo. Por ejemplo `proyectos\redes-mimarca`, con su propio `git init` y, si quieres respaldo, su propio repo privado. Cada marca vive en su carpeta y su repo; nunca se mezclan.
2. **Abre Claude Code en esa carpeta** y di "iniciemos la marca" o corre `/redes-sociales:iniciar-marca`. Es una entrevista por rondas: datos y contacto, redes y modo de publicación de cada cuenta (`zernio`, `chrome` o `manual`), público y voz, lo que nunca se publica, atributos que avisan o bloquean, plazos y topes, e identidad visual. Al final crea `CLAUDE.md`, `config/`, `marca/`, las carpetas de trabajo, `tools/redes.py` y el panel (`tools/panel.py`, `tools/panel-web/` y el acceso **Abrir panel**).
3. **Conecta la publicación** solo para las cuentas en modo `zernio`. Desde la carpeta de la marca:
   ```
   claude mcp add --transport http zernio-mimarca https://mcp.zernio.com/mcp
   ```
   Un MCP de Zernio por marca. Las cuentas en modo `chrome` o `manual` no necesitan nada.
   **Opcional: lectura automática con Composio.** Si quieres que Claude lea solo cifras, comentarios y mensajes de Instagram, Facebook (páginas) o YouTube (incluye Shorts), la entrevista lo pregunta en la Ronda 8c. Pasos: cuenta gratis en composio.dev (plan Hobby), conectar cada red en dashboard.composio.dev y registrar el MCP desde la carpeta de la marca:
   ```
   claude mcp add --transport http composio-mimarca https://connect.composio.dev/mcp --header "x-consumer-api-key: <clave-del-panel>"
   ```
   Si el panel da otro comando para Claude Code, usa el del panel. La clave nunca va al repo (no uses `--scope project`). Composio solo lee: publicar sigue por Zernio, `chrome` o `manual`, y nada que escriba se usa sin tu aprobación concreta. TikTok no va por Composio. Detalle en `skills/registrar-metricas/references/composio.md`.
4. **Identidad visual:** pon los logos en `assets/logos/` y corre `/redes-sociales:identidad-visual`. Queda en `config/visual.json` y `marca/guia-visual.md`. Llevarla a Canva o Higgsfield (`/redes-sociales:sincronizar-identidad`) es opcional.
5. **Primer ciclo de contenido:**
   - `/redes-sociales:investigar-nicho`: referencias del nicho con puntaje y semillas de idea.
   - `/redes-sociales:proponer-ideas`: propuestas ordenadas por respaldo; tú eliges el gancho.
   - `/redes-sociales:registrar-clip`: ficha del video y firma de aptitud.
   - `/redes-sociales:preparar-publicacion`: texto por red; tú apruebas.
   - `/redes-sociales:programar-y-sincronizar`: programa lo aprobado.
6. **Medir** entre 3 y 7 días después: `/redes-sociales:registrar-metricas`.
7. **Guardar:** commit en el repo de la marca. Los push los decides tú.

Para el día a día: `planificador-semanal`, `registrar-evento`, `historias`, `responder-pendientes`, `campana`, `crear-pieza` y `poda`.

Regla fija: Claude propone y redacta; la persona aprueba, publica y gasta.

## Para el mantenedor

**Publicar una versión:**
1. Sube `version` en `.claude-plugin/plugin.json` (si cambió `redes.py`, que coincida con su `VERSION`). Sin subir la versión, los usuarios no reciben los cambios.
2. Corre los tests: `python3 -W error -m unittest discover -s tests`.
3. Si tienes Claude Code en la terminal: `claude plugin validate .`
4. Commit y `git push`. Opcional: un tag `redes-sociales--v0.4.0`.

**Desarrollo local:** los enlaces de `tools/instalar-skills.ps1` siguen funcionando y muestran tus cambios al instante, sin prefijo (`/iniciar-marca`). Si además instalas el plugin, verás cada skill dos veces (con y sin prefijo). Elige uno: para desarrollar, quita el plugin o borra los enlaces de `%USERPROFILE%\.claude\skills` que apuntan a este repo; para probar lo que reciben los demás, quita los enlaces e instala el plugin. Otra opción es probar el plugin sin instalarlo: `claude --plugin-dir C:\Users\EQUIPO\Documents\proyectos\skill-redes-sociales`.
