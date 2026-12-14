# Pendientes

## Por construir
- [x] `redes.py` (única herramienta que escribe fichas), en `skills/iniciar-marca/scripts/`, con tests en `tests/`
- [x] Skills operativas escritas (`redes.py` 0.4.0, 74 tests); falta probarlas de punta a punta con una marca real
- [x] Deck rehecho como artefacto de Claude con las decisiones actuales (faltan por revisar a la vista algunas diapositivas)
- [x] Parámetros de `posts_create` revisados: solo `schedule_minutes` relativo, sin aprobación obligatoria, por defecto programa a 60 minutos
- [ ] Probar el horizonte máximo de `schedule_minutes` (14 días son unos 20.000 minutos)
- [ ] Revisar si `posts_update` o `posts_cross_post` aceptan una fecha absoluta

## Salido del ensayo con agente simulado (marca ficticia de cabañas)
- [x] Publicado exige enlace o motivo; firmar exige quién confirma (`--por`); atributos pueden bloquear
- [x] Entrevista en lenguaje llano, plazos en una sola pregunta, sin Zernio ni precios si todo es manual
- [x] Skill `registrar-metricas` (llena `seguimiento/consultas.csv` con `consulta-registrar`)
- [x] Skills de los módulos escritas (eventos, campana, historias, responder-pendientes, investigar-nicho, poda)
- [x] Segunda corrida simulada con otra marca (Café Gualilo); sus hallazgos están corregidos

- [x] Frontmatter de `campana` e `iniciar-marca` con dos puntos sin comillas (YAML inválido): corregido
- [x] Skills instaladas en el PC de RubertG con enlaces; aparecen las 16

## Distribución como plugin
- [x] `.claude-plugin/plugin.json` y `marketplace.json` (plugin `redes-sociales`, marketplace `rubertg-redes`, versión 0.4.0); `iniciar-marca` copia `redes.py` desde `${CLAUDE_SKILL_DIR}`
- [ ] Correr `claude plugin validate .` en el PC (no se pudo en el entorno de Claude)
- [x] Repo público con licencia MIT, DISCLAIMER.md y SECURITY.md
- [ ] Prueba de instalación real con `/plugin marketplace add RubertG/skill-redes-sociales` (por RubertG y por una persona sin acceso previo al repo)
- [ ] Confirmar que `${CLAUDE_SKILL_DIR}` se sustituye también con los enlaces de desarrollo

## Por verificar
- [ ] Seguridad de tokens de Zernio
- [ ] Publicación real en las cuatro redes
- [ ] Verificación del canal de YouTube por teléfono
- [ ] Si el detector de Meta marca las adaptaciones de la banda
- [ ] Si Meta exige un gasto mínimo en pauta
- [ ] Modo `chrome`: estabilidad de las interfaces nativas

## Por verificar en la primera prueba integral
- [ ] `investigar-nicho` con el navegador: qué redes se leen sin iniciar sesión y qué tan fiables son las cifras
- [ ] Que `proponer-ideas` dé propuestas concretas y no genéricas
- [ ] Herramientas de analítica y de bandeja del MCP de Zernio (nombres y alcance, para `registrar-metricas` y `responder-pendientes`)
- [x] Límites de las historias programadas verificados (2026-11-30): sin texto, stickers, enlaces ni música; 3 a 60 s, 100 MB; foto JPEG 8 MB
- [x] Mínimo de TikTok Ads Manager verificado (2026-11-30): más de 50 USD por campaña y 20 por grupo, por día

## Segunda corrida simulada (Café Gualilo, 2026-11-30)
- [x] Corregido: `puntaje` devuelve "dudoso" con muchas vistas y poca interacción; `video-nuevo --evento` valida y guarda el id completo; "(sin videos)" en carpeta vacía; `consultas.csv` con columna `tipo` y cabecera igual en la skill; `validar` ya no avisa para siempre por `publicado` confirmado con motivo; `poda-listar` incluye ideas elegidas y publicaciones atascadas; campo `--texto-en-pantalla` para historias
- [x] Corregido en las skills: contacto/WhatsApp en la entrevista, pregunta llana de avisar o bloquear, atributo para el peor caso, modo mixto por cuenta, formato de `topes`, "hasta 5" ideas adaptadas, gancho confirmado con dos aciertos, resumir (no copiar) textos hostiles, conteo del mínimo semanal
- [ ] Límite de honestidad: el script no puede comprobar que la dueña dijo "sí" (`--por`, `--motivo` son texto). La protección es de proceso; una versión futura podría pedir una frase de confirmación que la persona escribe
- [ ] `pub-estado publicado` no compara contra la fecha programada ni guarda la fecha real de publicación
- [ ] `investigar-nicho`: TikTok e Instagram bloquean la lectura automática (robots) desde herramientas web; falta probarlo con el navegador de la persona
- [ ] Un video con menores y adultos en el mismo cuadro depende de que el atributo se defina para el peor caso (probar en la entrevista real)

## Identidad visual y herramientas de diseño (nuevo, redes.py 0.4.0)
- [x] `config/visual.json` + `visual-validar`, `visual-id`, `visual-resumen` con tests
- [x] Skills `identidad-visual`, `sincronizar-identidad`, `crear-pieza` escritas, sin probar con las herramientas reales
- Las pruebas con Canva y Higgsfield (kit de marca, subida de logos, costos en créditos, marca de otra sesión) se definen con cada persona en el chat y dependen de su plugin y de su plan; no son parte del kit. La sincronización con estas herramientas es opcional.
- [ ] Revisión de marca de piezas generadas: solo es fiable si Claude puede ver la imagen

## Lectura con Composio (opcional, plugin 0.4.1)
- [x] Ronda 8c en `iniciar-marca`, campo `lectura` y `mcp_lectura` en `marca.yaml`, lectura en `registrar-metricas` y `responder-pendientes`, regla de solo lectura en `references/composio.md`
- [ ] Verificar en real: comando del MCP para Claude Code (URL `https://connect.composio.dev/mcp` con cabecera `x-consumer-api-key`, o el que muestre el panel)
- [ ] Verificar en real: cuenta de Instagram empresa o creador conectada, métricas de reels completas (vistas, alcance, guardados, compartidos)
- [ ] Verificar en real: YouTube con Shorts y Facebook página
- [ ] `redes.py` no lee `marca.yaml`: el valor de `lectura` (manual|composio; TikTok siempre manual) lo validan las skills, no el script

## Calendario y espacios (redes.py 0.5.0, plugin 0.5.0, WEB-83)
- [x] Ficha `espacio` (`espacio-nuevo`, `-listar`, `-editar`, `-estado`, `-cubrir`), `calendario_evento_id` en publicaciones, avisos en `validar` y `calendario-listar`, con tests
- [x] Bloque `calendario` en `marca.yaml`, pregunta en `iniciar-marca`, pasos en `planificador-semanal`, `preparar-publicacion` y `programar-y-sincronizar` (`references/calendario.md`)
- [ ] Verificar en real con el conector de Google Calendar: crear, actualizar y borrar eventos, eventos de día completo y zona horaria
- [ ] Modo manual con `.ics` para quien no usa Google Calendar
