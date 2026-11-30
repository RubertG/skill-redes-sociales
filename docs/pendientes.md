# Pendientes

## Por construir
- [x] `redes.py` (única herramienta que escribe fichas), en `skills/iniciar-marca/scripts/`, con tests en `tests/`
- [ ] Skills operativas (ver README)
- [ ] Rehacer el deck con las decisiones actuales
- [ ] Prueba de reutilización con la marca ficticia de cabañas (atributos propios, sin música)
- [x] Parámetros de `posts_create` revisados: solo `schedule_minutes` relativo, sin aprobación obligatoria, por defecto programa a 60 minutos
- [ ] Probar el horizonte máximo de `schedule_minutes` (14 días son unos 20.000 minutos)
- [ ] Revisar si `posts_update` o `posts_cross_post` aceptan una fecha absoluta

## Salido del ensayo con agente simulado (marca ficticia de cabañas)
- [x] Publicado exige enlace o motivo; firmar exige quién confirma (`--por`); atributos pueden bloquear
- [x] Entrevista en lenguaje llano, plazos en una sola pregunta, sin Zernio ni precios si todo es manual
- [ ] Skill `registrar-metricas` (quien llena `seguimiento/consultas.csv`)
- [ ] Skills de los módulos (calendario, pauta, historias, bandeja, nicho): hoy solo se crean las carpetas
- [ ] Segunda corrida simulada con otra marca, para confirmar que los arreglos funcionan

## Por verificar
- [ ] Seguridad de tokens de Zernio
- [ ] Publicación real en las cuatro redes
- [ ] Verificación del canal de YouTube por teléfono
- [ ] Si el detector de Meta marca las adaptaciones de la banda
- [ ] Si Meta exige un gasto mínimo en pauta
- [ ] Modo `chrome`: estabilidad de las interfaces nativas
