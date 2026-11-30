# Pendientes

## Por construir
- [x] `redes.py` (única herramienta que escribe fichas), en `skills/iniciar-marca/scripts/`, con tests en `tests/`
- [x] Skills operativas escritas (0.3.0 de `redes.py`, 61 tests); falta probarlas de punta a punta con una marca real
- [ ] Rehacer el deck con las decisiones actuales
- [ ] Prueba de reutilización con la marca ficticia de cabañas (atributos propios, sin música)
- [x] Parámetros de `posts_create` revisados: solo `schedule_minutes` relativo, sin aprobación obligatoria, por defecto programa a 60 minutos
- [ ] Probar el horizonte máximo de `schedule_minutes` (14 días son unos 20.000 minutos)
- [ ] Revisar si `posts_update` o `posts_cross_post` aceptan una fecha absoluta

## Salido del ensayo con agente simulado (marca ficticia de cabañas)
- [x] Publicado exige enlace o motivo; firmar exige quién confirma (`--por`); atributos pueden bloquear
- [x] Entrevista en lenguaje llano, plazos en una sola pregunta, sin Zernio ni precios si todo es manual
- [x] Skill `registrar-metricas` (llena `seguimiento/consultas.csv` con `consulta-registrar`)
- [x] Skills de los módulos escritas (eventos, campana, historias, responder-pendientes, investigar-nicho, poda)
- [ ] Segunda corrida simulada con otra marca, para confirmar que los arreglos funcionan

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
- [ ] Límites de las historias programadas (verificar si cambiaron)
- [ ] Mínimo de gasto de TikTok Ads Manager (verificar si cambió)
