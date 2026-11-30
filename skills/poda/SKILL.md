---
name: poda
description: Revisa y limpia lo viejo (ideas sin uso, publicaciones antiguas, interacciones guardadas), preguntando elemento por elemento. Usar una vez al mes o cuando algo llegue a su tope.
---

# poda

Mantiene el proyecto liviano. No borra nada sin permiso.

## Pasos

1. Lista los candidatos: `python tools/redes.py poda-listar`. Muestra ideas sin movimiento, publicaciones publicadas hace mucho e interacciones locales viejas, según los plazos de `config/plazos.yaml`.
2. Revisa con la persona **uno por uno** (o por grupos pequeños que ella vea):
   - **Ideas:** descartar (`idea-estado ID descartada`) o conservar. Una descartada puede archivarse después.
   - **Publicaciones publicadas viejas:** archivar con `python tools/redes.py pub-estado ID archivado`. Quedan en el historial, no se borran.
   - **Interacciones:** son archivos locales con datos de terceras personas. Si la persona confirma, se borran (con `device_request_delete_permission` si la carpeta lo exige; si no, se mueven a `_to_delete/` y se lo dices).
3. Revisa los topes: `referencias/ganchos.md` (15), `seguimiento/aprendizajes.md` (10), y condensa lo que sobre conservando lo que tenga evidencia.
4. Si algo se cambió en archivos versionados, deja listo el commit con un mensaje claro y pregunta antes de hacerlo. Los push los decide la persona.

## Reglas

- Nada se borra ni se archiva en bloque sin que ella lo vea.
- Lo que está fuera de Git (carpeta `interacciones/`, material bruto) requiere confirmación explícita antes de tocarlo.
- Un archivado nunca se borra: se puede volver a mirar.
