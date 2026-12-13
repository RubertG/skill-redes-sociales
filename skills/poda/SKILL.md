---
name: poda
description: Revisa y limpia lo viejo (ideas sin uso, publicaciones antiguas, interacciones guardadas), preguntando elemento por elemento. Usar una vez al mes o cuando algo llegue a su tope.
---

# poda

Mantiene el proyecto liviano. No borra nada sin permiso.

En Windows, si `python` no existe, usa `py -3 tools/redes.py ...` en su lugar.

## Pasos

1. Lista los candidatos: `python tools/redes.py poda-listar`. Muestra ideas viejas sin usar (nuevas, elegidas o descartadas), publicaciones ya publicadas hace mucho, publicaciones atascadas sin cambios en entrada, propuesto o aprobado, e interacciones locales viejas, según los plazos de `config/plazos.yaml`.
2. Revisa con la persona **uno por uno** (o por grupos pequeños que ella vea):
   - **Ideas:** descartar (`idea-estado ID descartada`) o conservar. Una descartada puede archivarse después.
   - **Publicaciones publicadas viejas:** archivar con `python tools/redes.py pub-estado ID archivado`. Quedan en el historial, no se borran.
   - **Publicaciones atascadas:** devolverlas a propuesto (`pub-estado ID propuesto`), archivarlas (`archivado`) o dejarlas, según diga la persona.
   - **Interacciones:** son archivos locales con datos de terceras personas. Si la persona confirma, se borran. Si el entorno no permite borrar (aparece "Operation not permitted" o no hay permiso de borrado), se mueven a `_to_delete/` dentro de la misma carpeta y se lo dices, para que los elimine ella.
3. Revisa los topes: `referencias/ganchos.md` (15), `seguimiento/aprendizajes.md` (10), y condensa lo que sobre conservando lo que tenga evidencia.
4. Si algo se cambió en archivos versionados, deja listo el commit con un mensaje claro y pregunta antes de hacerlo. Los push los decide la persona.

## Reglas

- Nada se borra ni se archiva en bloque sin que ella lo vea.
- Lo que está fuera de Git (carpeta `interacciones/`, material bruto) requiere confirmación explícita antes de tocarlo.
- Un archivado nunca se borra: se puede volver a mirar.
