---
name: historias
description: Planifica qué historias subir en los próximos días según eventos, ensayos o el ritmo de la marca, o sugiere ideas cuando no hay nada. Usar al planificar la semana o antes de un evento.
---

# historias

Arma el plan de historias de Instagram y Facebook (TikTok no tiene historias). Las historias son efímeras y de bajo esfuerzo: este plan debe ser liviano.

Se llama desde la raíz de la marca. Lee `config/marca.yaml`: si la marca no usa Instagram ni Facebook, dilo y detente.

## Pasos

1. Lee `marca/voz.md`, `pilares.md`, `nunca-se-publica.md` y `config/atributos.json`.
2. Mira lo que viene: `python tools/redes.py evento-listar --dias 14`.
3. Arma el plan del horizonte (por defecto 14 días):
   - **Con eventos:** una secuencia por cada uno. Antes: anuncio y cuenta regresiva (3 días, 1 día). El día: avance en vivo o detrás de cámaras. Después: gracias y un resumen en una imagen o clip.
   - **Con ensayos o actividades regulares:** una historia de lo que pasa, con un gancho pequeño (lo que se ensaya, una frase, una pregunta).
   - **Sin nada:** sugiere 2 o 3 momentos por semana a partir de los pilares: un adelanto, algo del día a día, una pregunta o encuesta para la audiencia, una respuesta a una duda frecuente.
4. Para cada historia indica: día y hora sugerida, red, qué grabar o fotografiar, el texto en pantalla (las historias programadas no llevan caption) y el objetivo (avisar, conversar, mostrar o llevar a escribir).
5. Presenta el plan completo y deja que la persona edite. Guárdalo como `historias/AAAA-MM-DD-plan.md`, en markdown libre.

## Límites de las historias programadas

Según lo investigado el 2026-11-30 (verifícalo si pasó tiempo, puede cambiar): programadas por un programador externo se publican sin caption, sin sticker de enlace y sin audio, con un máximo de 60 segundos y 100 MB. Los stickers de encuesta o de preguntas, y el audio, los pone la persona al publicar dentro de la app. Por eso una historia con stickers va en modo `manual`, aunque la cuenta use otro modo para sus videos.

## Pasar de plan a publicación

Una historia que se programa pasa por el flujo normal, con los mismos controles:

1. Registra su material con `registrar-clip` (es una ficha de video más, con sus atributos).
2. Crea la publicación con el formato de historia:
   ```
   python tools/redes.py pub-nueva ID --red instagram --formato historia --fecha-sugerida AAAA-MM-DDTHH:MM --programador manual
   ```
   Una historia no exige caption.
3. Avanza con `preparar-publicacion` y `programar-y-sincronizar`.

Las historias que la persona sube sola, sin programarlas, no hace falta registrarlas. El plan sirve de guía.

## Reglas

- Nada se publica sin que la persona lo apruebe y lo suba o confirme.
- Respeta `nunca-se-publica.md`: en historias es fácil mostrar de más (personas, lugares, precios).
- Si hay pocas historias que valga la pena hacer, es válido proponer pocas.
