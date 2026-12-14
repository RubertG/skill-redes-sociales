# Avisos por WhatsApp (opcional)

Mandan a la persona, a su propio WhatsApp, los enlaces de lo publicado (para confirmar y armar reportes) y, si lo pide, las ideas elegidas. Está **apagado por defecto**: la persona decide si lo activa.

## Activar

En `config/marca.yaml`:

```yaml
whatsapp: { canal: callmebot }   # o manual; sin el bloque, apagado
```

| Canal | Qué hace | Necesita |
|---|---|---|
| `callmebot` | Envía el mensaje solo, sin clic. Sirve para tareas programadas. | Activar CallMeBot (abajo) y dos variables de entorno. |
| `manual` | Imprime un enlace `wa.me` con el mensaje listo; la persona lo abre y toca enviar. | Nada (el teléfono es opcional). |

Para apagarlo, borra el bloque o deja `canal: ""`.

### CallMeBot

Servicio gratuito para mandarte mensajes a ti mismo. Solo envía al número que lo activó: no sirve para escribirle a otras personas.

1. Agrega a tus contactos el número de CallMeBot que publica su página (callmebot.com, sección WhatsApp) y mándale el mensaje de activación que indica ahí.
2. Te responde con tu `apikey`.
3. Define, fuera del repo (nunca en `config/` ni en Git):
   ```
   REDES_WHATSAPP_TELEFONO=+573001234567
   REDES_CALLMEBOT_APIKEY=<tu apikey>
   ```
   En Windows: `setx REDES_WHATSAPP_TELEFONO "+57..."` y abre una terminal nueva. En una tarea programada en la nube, cárgalas como variables o secretos del entorno.

Es un servicio de un tercero, sin garantía de entrega: si falla, el script lo dice y no marca nada como avisado.

## Lo publicado

```
python tools/redes.py aviso-publicadas            # vista previa, no envía ni marca
python tools/redes.py aviso-publicadas --enviar   # envía y marca avisado_en en cada ficha
```

Toma las publicaciones en `publicado` que aún no tienen `avisado_en`, con su red, título, fecha y enlace (`post_id`, o "sin enlace" si se confirmó sin él). Lo que ya se avisó no se repite. Los mensajes largos se parten en varios. Con `manual`, las publicaciones se marcan como avisadas al imprimir el enlace, aunque la persona no lo haya abierto todavía.

Cuándo correrlo:

- **Al sincronizar:** después de marcar algo como `publicado`, si `whatsapp` está activo, ofrece correr `aviso-publicadas --enviar`.
- **A una hora fija:** una tarea programada (del escritorio o en la nube) que corra la sincronización y luego `aviso-publicadas --enviar`. En la nube la salida a internet está cerrada por defecto: permite `api.callmebot.com` en la red del entorno, y el repo de la marca tiene que estar accesible desde ahí. Con `canal: manual` no tiene sentido programarlo, porque alguien tiene que tocar el enlace.

## Ideas

```
python tools/redes.py aviso-ideas ID [ID...]            # vista previa
python tools/redes.py aviso-ideas ID [ID...] --enviar
```

Manda, por idea: título, tipo y duración (reel, historia, video largo...), de qué trata, gancho, desarrollo, remate, qué grabar, borrador del texto y notas. Solo con aprobación explícita: muestra la vista previa, revisa que nada choque con `marca/nunca-se-publica.md` y envía cuando la persona diga que sí.
