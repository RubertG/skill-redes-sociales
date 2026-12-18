#!/usr/bin/env python3
"""panel.py: tablero local de la planificación de una marca (WEB-81).

Solo biblioteca estándar. Se abre con `python tools/redes.py panel`, nunca directamente.

Reglas:
- redes.py sigue siendo el único que escribe fichas. Cada acción del panel se traduce a los
  mismos comandos del CLI (`ejecutar`), con su validación y sus mensajes.
- Qué se puede mover y adónde lo decide este archivo a partir de las reglas de redes.py
  (`acciones_*`). La página solo muestra lo que recibe.
- Escuchar solo en 127.0.0.1, revisar la cabecera Host y exigir el token de sesión en toda
  la API. El token se crea al arrancar, se muestra solo en la ventana que abrió el panel y no se
  guarda en disco. Protege contra otras páginas abiertas en el navegador.
- Aprobar, firmar y marcar publicado sin enlace se confirman con un clic en el diálogo, que
  muestra el resumen, y quedan con el nombre de quien confirmó y la vía `panel` (WEB-93).
"""
import hashlib
import io
import json
import os
import re
import secrets
import sys
import webbrowser
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

import redes

DIR_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "panel-web")
DIAS_PUBLICADAS = 30
DIAS_AVISO_VENCE = 5
MAX_CUERPO = 64 * 1024
MOTIVO_PANEL = "confirmado por la persona en el panel"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

COLUMNAS = [
    {"id": "idea", "titulo": "Idea", "ayuda": "Ideas nuevas"},
    {"id": "elegida", "titulo": "Elegida", "ayuda": "Listas para grabar"},
    {"id": "grabada", "titulo": "Grabada", "ayuda": "Material listo, sin proponer"},
    {"id": "propuesta", "titulo": "Propuesta", "ayuda": "Esperan tu aprobación"},
    {"id": "aprobada", "titulo": "Aprobada", "ayuda": "Falta programarlas"},
    {"id": "programada", "titulo": "Programada", "ayuda": "Con fecha en el programador"},
    {"id": "publicada", "titulo": "Publicada", "ayuda": f"Últimos {DIAS_PUBLICADAS} días"},
]
COLUMNA_PUB = {"entrada": "grabada", "propuesto": "propuesta", "aprobado": "aprobada",
               "programado": "programada", "fallido": "programada", "publicado": "publicada"}
NOMBRE_FORMATO = {"video": "Video", "historia": "Historia", "foto": "Imagen", "carrusel": "Carrusel", "otro": "Otro"}
REDES_CONOCIDAS = ["instagram", "tiktok", "facebook", "youtube"]
TIPOS_ARCHIVO = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
                 ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon"}
EXT_LOGO = {".svg", ".png", ".jpg", ".jpeg", ".webp"}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "font-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class AccionError(Exception):
    def __init__(self, mensaje, estado=400):
        super().__init__(mensaje)
        self.estado = estado


# ---------- utilidades ----------

def version_archivo(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha1(f.read()).hexdigest()[:12]


def version_global(raiz):
    """Huella barata de todo lo que muestra el panel: cambia si alguien escribe una ficha."""
    h = hashlib.sha1()
    for sub in ("ideas", "videos", "publicaciones", "espacios", "config"):
        d = os.path.join(raiz, sub)
        if not os.path.isdir(d):
            continue
        for n in sorted(os.listdir(d)):
            if n.endswith((".md", ".json", ".yaml")):
                st = os.stat(os.path.join(d, n))
                h.update(f"{sub}/{n}:{st.st_mtime_ns}:{st.st_size};".encode())
    h.update(redes.hoy().isoformat().encode())
    return h.hexdigest()[:16]


def ejecutar(raiz, args):
    """Corre un comando de redes.py como lo haría el CLI. Devuelve (salida, avisos)."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            a = redes.construir_parser().parse_args(["--raiz", raiz, *args])
        except SystemExit:
            raise AccionError("Comando inválido: " + (err.getvalue().strip().splitlines() or ["?"])[-1])
        try:
            a.fn(raiz, a)
        except redes.Error as e:
            raise AccionError(str(e))
    return out.getvalue().strip(), err.getvalue().strip()


def campo(nombre, etiqueta, tipo="texto", valor="", requerido=False, opciones=None, ayuda=""):
    c = {"nombre": nombre, "etiqueta": etiqueta, "tipo": tipo, "valor": valor if valor is not None else "",
         "requerido": requerido}
    if opciones is not None:
        c["opciones"] = [{"valor": v, "etiqueta": e} for v, e in opciones]
    if ayuda:
        c["ayuda"] = ayuda
    return c


def accion(id_, etiqueta, destino=None, campos=None, peligro=False, calendario=False, descripcion=""):
    return {"id": id_, "etiqueta": etiqueta, "destino": destino, "campos": campos or [],
            "peligro": peligro, "calendario": calendario, "descripcion": descripcion}


def leer_marca(raiz):
    """Nombre y redes (con su programador) de config/marca.yaml, sin dependencias."""
    with open(os.path.join(raiz, "config", "marca.yaml"), encoding="utf-8") as f:
        texto = f.read()
    m = re.search(r"^nombre:\s*(.+?)\s*(#.*)?$", texto, re.M)
    nombre = m.group(1).strip("'\"") if m else os.path.basename(os.path.abspath(raiz))
    redes_marca, dentro = {}, False
    for linea in texto.splitlines():
        if re.match(r"^redes:\s*(#.*)?$", linea):
            dentro = True
            continue
        if dentro:
            m = re.match(r"^\s+([a-z0-9_]+):\s*(.*)$", linea)
            if m:
                p = re.search(r"programador:\s*([a-z-]+)", m.group(2))
                redes_marca[m.group(1)] = p.group(1) if p else ""
            elif linea.strip() and not linea.startswith((" ", "\t")):
                dentro = False
    return {"nombre": nombre, "redes": redes_marca}


def opciones_red(marca):
    nombres = list(marca["redes"]) or REDES_CONOCIDAS
    return [(r, r.capitalize()) for r in nombres]


def fecha_legible(iso):
    f = datetime.fromisoformat(iso[:10]).date()
    return f"{f.day} de {MESES[f.month - 1]}"


def recortar(t, n=140):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[:n - 1] + "…"


def fecha_input(txt):
    """'2026-12-20' o '2026-12-20T18:00' -> valor para <input type=datetime-local>."""
    if not txt:
        return ""
    return txt[:16] if "T" in txt else txt[:10] + "T09:00"


# ---------- lectura: el tablero ----------

class Contexto:
    """Todo lo que se lee una vez por petición."""

    def __init__(self, raiz):
        self.raiz = raiz
        self.hoy = redes.hoy()
        self.marca = leer_marca(raiz)
        self.ideas = [(r, d) for r, d, _ in redes.todas_ideas(raiz)]
        self.videos = {}
        dv = redes.dir_videos(raiz)
        if os.path.isdir(dv):
            for n in sorted(os.listdir(dv)):
                if n.endswith(".md"):
                    ruta = os.path.join(dv, n)
                    self.videos[n[:-3]] = (ruta, redes.leer_ficha(ruta)[0])
        self.pubs = [(r, d) for r, d, _ in redes.todas_pubs(raiz)]
        self.espacios = [(r, d) for r, d, _ in redes.todos_espacios(raiz)]
        self.idea_de_video = {d["video_id"]: d for _, d in self.ideas if d.get("video_id")}
        self.atributos = redes.cargar_atributos(raiz)
        self.plazo = redes.plazo_vencimiento(raiz)

    def video(self, vid):
        return (self.videos.get(vid) or (None, {}))[1]

    def tipo(self, vid, formato):
        idea = self.idea_de_video.get(vid)
        if idea and idea.get("tipo") in redes.IDEA_TIPOS:
            return redes.IDEA_TIPOS[idea["tipo"]][1]
        return NOMBRE_FORMATO.get(formato, formato.capitalize())


def tipo_idea(d):
    if d.get("tipo") in redes.IDEA_TIPOS:
        return redes.IDEA_TIPOS[d["tipo"]][1]
    return NOMBRE_FORMATO.get(d.get("formato", ""), "Otro")


def detalle(*pares):
    return [{"etiqueta": e, "valor": str(v)} for e, v in pares if v not in (None, "", [], {})]


def acciones_idea(ctx, d):
    tipos = [(k, v[1]) for k, v in redes.IDEA_TIPOS.items()]
    elegir = accion("elegir", "Elegir para grabar", "elegida", [
        campo("tipo", "Tipo de pieza", "select", d.get("tipo", ""), True, tipos),
        campo("descripcion", "De qué trata", "area", d.get("descripcion", ""), True),
        campo("gancho", "Gancho (primeros segundos)", "texto", d.get("gancho", ""), True),
    ], descripcion="Para elegirla tiene que estar lista para producir.")
    attrs = [campo("attr_" + x["clave"], x.get("pregunta") or x["clave"],
                   "select" if x.get("opciones") else "texto", "", bool(x.get("obligatorio")),
                   [(o, o.replace("_", " ")) for o in x["opciones"]] if x.get("opciones") else None)
             for x in ctx.atributos]
    grabar = accion("registrar_video", "Registrar el video grabado", "grabada", [
        campo("descripcion", "Descripción del video", "area", d.get("descripcion") or d["titulo"], True),
        campo("drive_url", "Enlace de Drive", "url", "", False, ayuda="Dónde quedó el archivo (opcional)."),
        *attrs,
    ], descripcion="Crea la ficha del video y marca la idea como convertida.")
    editar = accion("editar", "Editar idea", None, [
        campo("titulo", "Título", "texto", d["titulo"], True),
        campo("tipo", "Tipo de pieza", "select", d.get("tipo", ""), False,
              tipos if d.get("tipo") else [("", "Sin definir")] + tipos),
        campo("descripcion", "De qué trata", "area", d.get("descripcion", "")),
        campo("gancho", "Gancho", "texto", d.get("gancho", "")),
    ])
    descartar = accion("descartar", "Descartar idea", "archivo", peligro=True)
    if d["estado"] == "nueva":
        return [elegir, grabar, editar, descartar]
    return [grabar, accion("volver", "Devolver a ideas", "idea"), editar, descartar]


def acciones_crear():
    """Lo que se puede crear desde el panel sin partir de una ficha (por ahora, ideas)."""
    tipos = [(k, v[1]) for k, v in redes.IDEA_TIPOS.items()]
    origenes = [("propia", "Propia"), ("nicho", "Del nicho"), ("evento", "Evento o fecha"),
                ("bandeja", "Bandeja (comentarios, mensajes)"), ("otro", "Otro")]
    return [accion("nueva_idea", "Nueva idea", "idea", [
        campo("titulo", "Título", "texto", "", True),
        campo("tipo", "Tipo de pieza", "select", "", False, [("", "Sin definir")] + tipos),
        campo("descripcion", "De qué trata", "area", ""),
        campo("gancho", "Gancho (primeros segundos)", "texto", ""),
        campo("origen", "De dónde salió", "select", "propia", True, origenes),
    ], descripcion="Queda en la columna Idea. Para elegirla después hacen falta tipo, descripción y gancho.")]


def crear(raiz, accion_id, valores):
    spec = next((a for a in acciones_crear() if a["id"] == accion_id), None)
    if not spec:
        raise AccionError("Eso no se puede crear desde el panel.")
    faltan = [c["etiqueta"] for c in spec["campos"] if c["requerido"] and not valor(valores, c["nombre"])]
    if faltan:
        raise AccionError("Falta: " + ", ".join(faltan) + ".")
    opciones = {c["nombre"]: {o["valor"] for o in c["opciones"]} for c in spec["campos"] if c.get("opciones")}
    for nombre, validas in opciones.items():
        if valor(valores, nombre) not in validas:
            raise AccionError(f"Valor inválido en {nombre}.")
    args = ["idea-nueva", "--titulo", valor(valores, "titulo"), "--origen", valor(valores, "origen")]
    for nombre in ("tipo", "descripcion", "gancho"):
        if valor(valores, nombre):
            args += ["--" + nombre, valor(valores, nombre)]
    ejecutar(raiz, args)
    return {"mensaje": "Idea guardada en la columna Idea.", "avisos": []}


def tarjeta_idea(ctx, ruta, d):
    return {
        "clase": "idea", "id": d["id"], "columna": "idea" if d["estado"] == "nueva" else "elegida",
        "estado": d["estado"], "titulo": d["titulo"], "tipo": tipo_idea(d), "red": "", "fecha": "",
        "resumen": recortar(d.get("gancho") or d.get("descripcion") or d.get("resumen")),
        "detalle": detalle(("Gancho", d.get("gancho")), ("De qué trata", d.get("descripcion")),
                           ("Duración", d.get("duracion")), ("Qué grabar", d.get("que_grabar")),
                           ("Pilar", d.get("pilar")), ("Origen", d.get("origen")), ("Creada", d.get("creada"))),
        "avisos": [], "version": version_archivo(ruta), "acciones": acciones_idea(ctx, d),
    }


def campo_por(etiqueta, video, requerido=True, ayuda="Tu nombre: la persona dueña de la marca."):
    return campo("por", etiqueta, "texto", video.get("aptitud_por", ""), requerido, ayuda=ayuda)


def accion_firmar(video):
    return accion("firmar", "Firmar aptitud", None, [campo_por("Quién firma", video)],
                  descripcion=f"Firmas que el video «{recortar(video.get('descripcion'), 80)}» se puede publicar "
                              "(permisos, música, datos).")


def resumen_pub(d):
    partes = [f"Red: {d['red']}"]
    if d.get("fecha_sugerida"):
        partes.append(f"fecha sugerida: {fecha_legible(d['fecha_sugerida'])}")
    if d.get("titulo"):
        partes.append(f"título: «{recortar(d['titulo'], 80)}»")
    if d.get("caption"):
        partes.append(f"caption: «{recortar(d['caption'])}»")
    return "; ".join(partes) + "."


def acciones_video(ctx, video):
    fmt_idea = (ctx.idea_de_video.get(video["id"]) or {}).get("formato", "video")
    crear = accion("crear_pub", "Proponer en una red", "propuesta", [
        campo("red", "Red", "select", next(iter(ctx.marca["redes"]), "instagram"), True, opciones_red(ctx.marca)),
        campo("formato", "Formato", "select", fmt_idea if fmt_idea in redes.FORMATOS_PUB else "video", True,
              [(f, NOMBRE_FORMATO[f]) for f in redes.FORMATOS_PUB]),
        campo("titulo", "Título", "texto", "", False, ayuda="Obligatorio en YouTube."),
        campo("caption", "Caption", "area", "", False, ayuda="Obligatorio salvo en historias."),
        campo("hashtags", "Hashtags", "texto", "", False, ayuda="Separados por coma."),
        campo("fecha_sugerida", "Fecha sugerida", "fecha"),
    ], descripcion="Crea la publicación y la deja propuesta para aprobar.")
    editar = accion("editar", "Editar video", None, [
        campo("descripcion", "Descripción", "area", video.get("descripcion", ""), True),
        campo("idea_central", "Idea central", "texto", video.get("idea_central", "")),
        campo("origen", "Origen", "texto", video.get("origen", "")),
        campo("ruta_local", "Ruta del archivo", "texto", video.get("ruta_local", "")),
        campo("drive_url", "Enlace de Drive", "url", video.get("drive_url", "")),
    ], descripcion="Corrige los datos del video. No cambia la aptitud firmada.")
    out = [crear]
    if video.get("aptitud") != "firmada":
        out.append(accion_firmar(video))
    out.append(editar)
    return out


def tarjeta_video(ctx, ruta, v):
    avisos = [] if v.get("aptitud") == "firmada" else [{"nivel": "atencion", "texto": "Aptitud sin firmar"}]
    return {
        "clase": "video", "id": v["id"], "columna": "grabada", "estado": "sin publicación",
        "titulo": recortar(v.get("descripcion"), 80), "tipo": ctx.tipo(v["id"], "video"), "red": "", "fecha": "",
        "resumen": recortar(v.get("idea_central")),
        "detalle": detalle(("Descripción", v.get("descripcion")), ("Idea central", v.get("idea_central")),
                           ("Drive", v.get("drive_url")), ("Aptitud", v.get("aptitud")),
                           ("Atributos", ", ".join(f"{k}: {x}" for k, x in (v.get("atributos") or {}).items())),
                           ("Creado", v.get("creado"))),
        "avisos": avisos, "version": version_archivo(ruta), "acciones": acciones_video(ctx, v),
    }


def campos_editar_pub(d):
    return [campo("titulo", "Título", "texto", d.get("titulo", "")),
            campo("caption", "Caption", "area", d.get("caption", "")),
            campo("hashtags", "Hashtags", "texto", ", ".join(d.get("hashtags") or []), ayuda="Separados por coma."),
            campo("texto_pantalla", "Texto en pantalla", "texto", d.get("texto_pantalla", "")),
            campo("fecha_sugerida", "Fecha sugerida", "fecha", (d.get("fecha_sugerida") or "")[:10])]


def acciones_pub(ctx, d, video):
    e = d["estado"]
    editar = accion("editar", "Editar publicación", None, campos_editar_pub(d))
    archivar = accion("archivar", "Archivar", "archivo", [campo("motivo", "Motivo", "texto", "", False)], peligro=True)
    mover_fecha = accion("mover_fecha", "Cambiar fecha sugerida", None,
                         [campo("fecha", "Nueva fecha", "fecha", (d.get("fecha_sugerida") or "")[:10], True)],
                         calendario=True, descripcion="También puedes arrastrarla a otro día en el calendario.")
    programador = d.get("programador") or ctx.marca["redes"].get(d["red"], "")
    programar = accion("programar", "Programar", "programada", [
        campo("fecha_programada", "Fecha y hora", "fechahora",
              fecha_input(d.get("fecha_programada") or d.get("fecha_sugerida")), True),
        campo("programador", "Dónde se programa", "select", programador, True,
              [(p, p) for p in sorted(redes.PROGRAMADORES)]),
    ], descripcion="Márcala cuando ya esté cargada en el programador o lista para subir a mano.")
    firmar = [] if video.get("aptitud") == "firmada" else [accion_firmar(video)]
    if e == "entrada":
        return [accion("proponer", "Proponer", "propuesta", [
            campo("caption", "Caption", "area", d.get("caption", ""), d.get("formato") != "historia"),
            campo("titulo", "Título", "texto", d.get("titulo", ""), d["red"] == "youtube"),
        ]), *firmar, mover_fecha, editar, archivar]
    if e == "propuesto":
        sin_firma = video.get("aptitud") != "firmada"
        aprobar = accion("aprobar", "Aprobar", "aprobada", [campo_por("Quién aprueba", video)],
                         descripcion=f"Apruebas el texto y el video tal como están. {resumen_pub(d)}"
                                     + (" También firmas que el video se puede publicar." if sin_firma else "")
                                     + " Igual que en el chat o la terminal: no hace falta repetirlo allá.")
        return [aprobar, *firmar, mover_fecha, editar, archivar]
    if e == "aprobado":
        return [programar, accion("devolver", "Devolver a propuesta", "propuesta",
                                  [campo("motivo", "Motivo", "texto")]), mover_fecha, editar, archivar]
    if e in ("programado", "fallido"):
        publicar = accion("publicar", "Marcar publicada", "publicada", [
            campo("post_id", "Enlace de la publicación", "url", d.get("post_id", ""), False,
                  ayuda="Con el enlace no hace falta decir quién confirma."),
            campo("fecha", "Fecha en que salió", "fecha", ctx.hoy.isoformat(), True),
            campo_por("Quién confirma que ya salió (solo sin enlace)", video, False),
        ], descripcion=resumen_pub(d))
        if e == "programado":
            return [publicar, accion("desprogramar", "Volver a aprobada", "aprobada"),
                    accion("fallida", "Marcar fallida", None, [campo("motivo", "Qué pasó", "texto", "", True)],
                           peligro=True), editar, archivar]
        programar["etiqueta"] = "Reintentar programación"
        return [programar, accion("devolver", "Devolver a propuesta", "propuesta",
                                  [campo("motivo", "Motivo", "texto")]), editar, archivar]
    if e == "publicado":
        return [editar, archivar]
    return []


def avisos_pub(ctx, d, video):
    out = []
    if d["estado"] == "fallido":
        out.append({"nivel": "peligro", "texto": "Falló al publicar"})
    if d["estado"] in ("entrada", "propuesto") and video.get("aptitud") != "firmada":
        out.append({"nivel": "atencion", "texto": "Aptitud sin firmar"})
    if d["estado"] == "aprobado" and d.get("aprobado_en"):
        quedan = ctx.plazo - (ctx.hoy - datetime.fromisoformat(d["aprobado_en"]).date()).days
        if quedan <= DIAS_AVISO_VENCE:
            out.append({"nivel": "atencion", "texto": f"La aprobación vence en {max(quedan, 0)} días"})
    if d["estado"] == "programado" and d.get("fecha_programada"):
        if datetime.fromisoformat(d["fecha_programada"]).date() < ctx.hoy:
            out.append({"nivel": "atencion", "texto": "Ya pasó la fecha: ¿salió?"})
    bloq = redes.bloqueos(ctx.raiz, video) if video else []
    if bloq:
        out.append({"nivel": "peligro", "texto": "Bloqueada: " + ", ".join(bloq)})
    return out


def fecha_pub(d):
    if d["estado"] == "publicado":
        return d.get("publicado_en") or d.get("fecha_programada") or ""
    return d.get("fecha_programada") or d.get("fecha_sugerida") or ""


def tarjeta_pub(ctx, ruta, d):
    video = ctx.video(d["video_id"])
    return {
        "clase": "publicacion", "id": d["id"], "columna": COLUMNA_PUB[d["estado"]], "estado": d["estado"],
        "titulo": d.get("titulo") or recortar(video.get("descripcion") or "(video no encontrado)", 80),
        "tipo": ctx.tipo(d["video_id"], d.get("formato", "video")), "red": d["red"], "fecha": fecha_pub(d),
        "fecha_fija": d["estado"] in ("programado", "publicado", "fallido"),
        "resumen": recortar(d.get("caption")),
        "detalle": detalle(("Caption", d.get("caption")), ("Hashtags", " ".join("#" + h for h in d.get("hashtags") or [])),
                           ("Fecha sugerida", d.get("fecha_sugerida")), ("Fecha programada", d.get("fecha_programada")),
                           ("Programador", d.get("programador")), ("Enlace", d.get("post_id")),
                           ("Aprobada el", d.get("aprobado_en")), ("Publicada el", d.get("publicado_en")),
                           ("Video", video.get("descripcion")), ("Aptitud del video", video.get("aptitud")),
                           ("Historial", " · ".join((d.get("historial") or [])[-4:]))),
        "avisos": avisos_pub(ctx, d, video), "version": version_archivo(ruta), "acciones": acciones_pub(ctx, d, video),
    }


def item_espacio(ctx, ruta, d):
    return {
        "clase": "espacio", "id": d["id"], "fecha": d["fecha"], "red": d["red"], "titulo": d["titulo"],
        "tipo": NOMBRE_FORMATO.get(d.get("formato", ""), d.get("formato", "")), "estado": d["estado"],
        "resumen": recortar(d.get("nota")), "avisos": [], "version": version_archivo(ruta),
        "detalle": detalle(("Fecha", d["fecha"]), ("Red", d["red"]), ("Nota", d.get("nota"))),
        "acciones": [
            accion("mover_fecha", "Cambiar fecha", None, [campo("fecha", "Nueva fecha", "fecha", d["fecha"][:10], True)],
                   calendario=True, descripcion="También puedes arrastrarlo a otro día en el calendario."),
            accion("editar", "Editar espacio", None, [campo("titulo", "Título", "texto", d["titulo"], True),
                                                      campo("nota", "Nota", "area", d.get("nota", ""))]),
            accion("cancelar", "Cancelar espacio", None, [campo("motivo", "Motivo", "texto")], peligro=True),
        ],
    }


def construir_tablero(raiz):
    ctx = Contexto(raiz)
    tarjetas, ocultas = [], 0
    for ruta, d in ctx.ideas:
        if d["estado"] in ("nueva", "elegida"):
            tarjetas.append(tarjeta_idea(ctx, ruta, d))
    con_pub = {d["video_id"] for _, d in ctx.pubs}
    for vid, (ruta, v) in ctx.videos.items():
        if v["id"] not in con_pub:
            tarjetas.append(tarjeta_video(ctx, ruta, v))
    for ruta, d in ctx.pubs:
        if d["estado"] == "archivado":
            continue
        if d["estado"] == "publicado":
            f = fecha_pub(d)
            if f and (ctx.hoy - datetime.fromisoformat(f).date()).days > DIAS_PUBLICADAS:
                ocultas += 1
                continue
        tarjetas.append(tarjeta_pub(ctx, ruta, d))
    espacios = [item_espacio(ctx, r, d) for r, d in ctx.espacios if d["estado"] == "abierto"]
    tarjetas.sort(key=lambda t: (t["fecha"] or "9999", t["titulo"].lower()))
    espacios.sort(key=lambda e: e["fecha"])
    return {
        "marca": {"nombre": ctx.marca["nombre"], "logo": bool(ruta_logo(raiz))},
        "hoy": ctx.hoy.isoformat(), "version": version_global(raiz), "columnas": COLUMNAS,
        "tarjetas": tarjetas, "espacios": espacios, "ocultas": {"publicadas_antiguas": ocultas},
        "redes": [r for r, _ in opciones_red(ctx.marca)], "crear": acciones_crear(),
    }


def buscar(raiz, clase, ficha_id):
    t = construir_tablero(raiz)
    for x in t["tarjetas"] + t["espacios"]:
        if x["clase"] == clase and x["id"] == ficha_id:
            return x
    raise AccionError("Esa ficha ya no está en el tablero. Se recargó la vista.", 409)


# ---------- escritura: acciones ----------

def valor(valores, nombre):
    v = valores.get(nombre, "")
    if not isinstance(v, str):
        raise AccionError(f"Valor inválido en {nombre}.")
    return v.strip()


def editar_si_cambia(raiz, cmd, ficha_id, actual, valores, campos):
    """Corre `cmd ID --campo valor` solo con lo que cambió. Devuelve avisos."""
    args = []
    for nombre, opcion in campos:
        if nombre not in valores:
            continue
        nuevo, viejo = valor(valores, nombre), actual.get(nombre, "")
        if isinstance(viejo, list):
            viejo = ", ".join(viejo)
        if nuevo != (viejo or ""):
            args += [opcion, nuevo]
    if not args:
        return ""
    return ejecutar(raiz, [cmd, ficha_id, *args])[1]


def ficha_actual(raiz, clase, ficha_id):
    if clase == "idea":
        return redes.leer_ficha(os.path.join(redes.dir_ideas(raiz), ficha_id + ".md"))[0]
    if clase == "video":
        return redes.cargar_video(raiz, ficha_id)[1]
    if clase == "publicacion":
        return redes.cargar_pub(raiz, ficha_id)[1]
    return redes.cargar_espacio(raiz, ficha_id)[1]


def firmar_si_hace_falta(raiz, video_id, valores):
    video = redes.cargar_video(raiz, video_id)[1]
    if video.get("aptitud") == "firmada":
        return ""
    por = valor(valores, "por")
    if not por:
        raise AccionError("Escribe quién firma la aptitud.")
    return ejecutar(raiz, ["video-aptitud", video_id, "--firmar", "--por", por, "--via", "panel"])[1]


def correr(raiz, clase, ficha_id, accion_id, valores):
    """Traduce la acción a comandos de redes.py. Devuelve (mensaje, avisos)."""
    avisos = []
    d = ficha_actual(raiz, clase, ficha_id)

    if clase == "idea":
        if accion_id == "elegir":
            avisos.append(editar_si_cambia(raiz, "idea-editar", ficha_id, d, valores,
                                           [("tipo", "--tipo"), ("descripcion", "--descripcion"), ("gancho", "--gancho")]))
            ejecutar(raiz, ["idea-estado", ficha_id, "elegida"])
            return "Idea elegida para grabar.", avisos
        if accion_id == "volver":
            ejecutar(raiz, ["idea-estado", ficha_id, "nueva"])
            return "La idea volvió a la lista de ideas.", avisos
        if accion_id == "descartar":
            ejecutar(raiz, ["idea-estado", ficha_id, "descartada"])
            return "Idea descartada.", avisos
        if accion_id == "editar":
            avisos.append(editar_si_cambia(raiz, "idea-editar", ficha_id, d, valores,
                                           [("titulo", "--titulo"), ("tipo", "--tipo"),
                                            ("descripcion", "--descripcion"), ("gancho", "--gancho")]))
            return "Idea actualizada.", avisos
        if accion_id == "registrar_video":
            args = ["video-nuevo", "--descripcion", valor(valores, "descripcion"), "--idea-central", d["titulo"],
                    "--origen", "idea"]
            if valor(valores, "drive_url"):
                args += ["--drive-url", valor(valores, "drive_url")]
            for k in sorted(valores):
                if k.startswith("attr_") and valor(valores, k):
                    args += ["--attr", f"{k[5:]}={valor(valores, k)}"]
            salida, aviso = ejecutar(raiz, args)
            avisos.append(aviso)
            ejecutar(raiz, ["idea-estado", ficha_id, "convertida", "--video", salida.splitlines()[-1]])
            return "Video registrado. Falta firmar su aptitud antes de aprobar.", avisos

    if clase in ("video", "publicacion") and accion_id == "firmar":
        vid = ficha_id if clase == "video" else d["video_id"]
        avisos.append(firmar_si_hace_falta(raiz, vid, valores))
        return "Aptitud firmada.", avisos

    if clase == "video" and accion_id == "editar":
        avisos.append(editar_si_cambia(raiz, "video-editar", ficha_id, d, valores,
                                       [(c, "--" + c.replace("_", "-")) for c in redes.CAMPOS_VIDEO]))
        return "Video actualizado.", avisos

    if clase == "video" and accion_id == "crear_pub":
        args = ["pub-nueva", ficha_id, "--red", valor(valores, "red"), "--formato", valor(valores, "formato") or "video"]
        for nombre, opcion in (("titulo", "--titulo"), ("caption", "--caption"), ("hashtags", "--hashtags"),
                               ("fecha_sugerida", "--fecha-sugerida")):
            if valor(valores, nombre):
                args += [opcion, valor(valores, nombre)]
        pid, aviso = ejecutar(raiz, args)
        avisos.append(aviso)
        try:
            ejecutar(raiz, ["pub-estado", pid, "propuesto"])
        except AccionError as e:
            return f"La publicación quedó creada en Grabada, pero no se pudo proponer: {e}", avisos
        return "Publicación propuesta. Ya puedes aprobarla aquí o en el chat.", avisos

    if clase == "publicacion":
        if accion_id == "editar":
            avisos.append(editar_si_cambia(raiz, "pub-editar", ficha_id, d, valores, [
                ("titulo", "--titulo"), ("caption", "--caption"), ("hashtags", "--hashtags"),
                ("texto_pantalla", "--texto-en-pantalla"), ("fecha_sugerida", "--fecha-sugerida")]))
            return "Publicación actualizada.", avisos
        if accion_id == "mover_fecha":
            nueva = valor(valores, "fecha")[:10]
            vieja = d.get("fecha_sugerida") or ""
            ejecutar(raiz, ["pub-editar", ficha_id, "--fecha-sugerida", nueva + (vieja[10:] if len(vieja) > 10 else "")])
            return f"Nueva fecha sugerida: {fecha_legible(nueva)}.", avisos
        if accion_id == "proponer":
            avisos.append(editar_si_cambia(raiz, "pub-editar", ficha_id, d, valores,
                                           [("caption", "--caption"), ("titulo", "--titulo")]))
            ejecutar(raiz, ["pub-estado", ficha_id, "propuesto"])
            return "Publicación propuesta.", avisos
        if accion_id == "aprobar":
            if not valor(valores, "por"):
                raise AccionError("Escribe quién aprueba.")
            avisos.append(firmar_si_hace_falta(raiz, d["video_id"], valores))
            ejecutar(raiz, ["pub-estado", ficha_id, "aprobado", "--por", valor(valores, "por"), "--via", "panel"])
            return "Aprobada. Queda lista para programar.", avisos
        if accion_id == "programar":
            avisos.append(editar_si_cambia(raiz, "pub-editar", ficha_id, d, valores,
                                           [("fecha_programada", "--fecha-programada"), ("programador", "--programador")]))
            ejecutar(raiz, ["pub-estado", ficha_id, "programado"])
            return "Programada.", avisos
        if accion_id in ("devolver", "desprogramar"):
            destino = "propuesto" if accion_id == "devolver" else "aprobado"
            args = ["pub-estado", ficha_id, destino]
            if valor(valores, "motivo"):
                args += ["--motivo", valor(valores, "motivo")]
            ejecutar(raiz, args)
            return "Estado actualizado.", avisos
        if accion_id == "fallida":
            ejecutar(raiz, ["pub-estado", ficha_id, "fallido", "--motivo", valor(valores, "motivo")])
            return "Marcada como fallida.", avisos
        if accion_id == "archivar":
            args = ["pub-estado", ficha_id, "archivado"]
            if valor(valores, "motivo"):
                args += ["--motivo", valor(valores, "motivo")]
            ejecutar(raiz, args)
            return "Publicación archivada.", avisos
        if accion_id == "publicar":
            avisos.append(editar_si_cambia(raiz, "pub-editar", ficha_id, d, valores, [("post_id", "--post-id")]))
            args = ["pub-estado", ficha_id, "publicado", "--fecha", valor(valores, "fecha")]
            con_enlace = bool(valor(valores, "post_id") or d.get("post_id"))
            if not con_enlace:
                if not valor(valores, "por"):
                    raise AccionError("Sin enlace, escribe quién confirma que ya salió.")
                args += ["--motivo", MOTIVO_PANEL, "--por", valor(valores, "por"), "--via", "panel"]
            salida, aviso = ejecutar(raiz, args)
            avisos.append(aviso)
            return "Marcada como publicada.", avisos

    if clase == "espacio":
        if accion_id == "mover_fecha":
            nueva = valor(valores, "fecha")[:10]
            ejecutar(raiz, ["espacio-editar", ficha_id, "--fecha", nueva + (d["fecha"][10:] if len(d["fecha"]) > 10 else "")])
            return f"Espacio movido al {fecha_legible(nueva)}.", avisos
        if accion_id == "editar":
            avisos.append(editar_si_cambia(raiz, "espacio-editar", ficha_id, d, valores,
                                           [("titulo", "--titulo"), ("nota", "--nota")]))
            return "Espacio actualizado.", avisos
        if accion_id == "cancelar":
            args = ["espacio-estado", ficha_id, "cancelado"]
            if valor(valores, "motivo"):
                args += ["--motivo", valor(valores, "motivo")]
            ejecutar(raiz, args)
            return "Espacio cancelado.", avisos

    raise AccionError("Acción desconocida.")


def aplicar_accion(raiz, cuerpo):
    """Valida la petición contra el tablero actual y la ejecuta."""
    if not isinstance(cuerpo, dict):
        raise AccionError("Petición inválida.")
    clase, ficha_id, accion_id = cuerpo.get("clase"), cuerpo.get("id"), cuerpo.get("accion")
    valores = cuerpo.get("valores") or {}
    if not all(isinstance(x, str) and x for x in (clase, ficha_id, accion_id)) or not isinstance(valores, dict):
        raise AccionError("Petición inválida.")
    if clase == "nueva":
        return crear(raiz, accion_id, valores)
    if not re.fullmatch(r"[0-9a-z_-]+", ficha_id):
        raise AccionError("Id inválido.")
    actual = buscar(raiz, clase, ficha_id)
    if cuerpo.get("version") != actual["version"]:
        raise AccionError("La ficha cambió mientras la mirabas (quizá desde la terminal). Se recargó la vista: "
                          "revisa y vuelve a intentarlo.", 409)
    spec = next((a for a in actual["acciones"] if a["id"] == accion_id), None)
    if not spec:
        raise AccionError("Ese movimiento no está permitido desde el estado actual.")
    if spec["calendario"]:
        try:
            datetime.fromisoformat(valor(valores, "fecha")[:10])
        except ValueError:
            raise AccionError("Fecha inválida.")
    faltan = [c["etiqueta"] for c in spec["campos"] if c["requerido"] and not valor(valores, c["nombre"])]
    if faltan:
        raise AccionError("Falta: " + ", ".join(faltan) + ".")
    mensaje, avisos = correr(raiz, clase, ficha_id, accion_id, valores)
    return {"mensaje": mensaje, "avisos": [a for a in avisos if a]}


# ---------- tema de marca ----------

def luminancia(hex_):
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste(a, b):
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mezclar(hex_, con, t):
    a = [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(con[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def oscurecer_hasta(hex_, fondo, minimo):
    """Oscurece el color de a poco hasta que contraste con el fondo."""
    c = hex_
    for i in range(1, 21):
        if contraste(c, fondo) >= minimo:
            return c
        c = mezclar(hex_, "#000000", i * 0.05)
    return c


NEUTRO = "#3d4b5c"
BLANCO, TINTA = "#ffffff", "#16191d"


def color_por_rol(visual, *roles):
    for rol in roles:
        for c in visual.get("colores") or []:
            if rol in str(c.get("rol", "")).lower() and redes.HEX.fullmatch(str(c.get("hex", ""))):
                return c["hex"].lower()
    return ""


def fuente_por_uso(visual, *usos):
    for f in visual.get("fuentes") or []:
        if any(u in str(f.get("uso", "")).lower() for u in usos):
            nombre = str(f.get("nombre", ""))
            if re.fullmatch(r"[\w \-]{1,60}", nombre):
                return nombre
    return ""


def tema(raiz):
    """Variables CSS de la marca. Siempre con contraste suficiente; sin visual.json, tema neutro."""
    try:
        visual = redes.cargar_visual(raiz)
    except redes.Error:
        visual = {}
    principal = color_por_rol(visual, "principal", "primario") or NEUTRO
    acento = color_por_rol(visual, "acento", "secundario") or principal
    sobre = BLANCO if contraste(principal, BLANCO) >= contraste(principal, TINTA) else TINTA
    boton = principal if contraste(principal, sobre) >= 4.5 else oscurecer_hasta(principal, BLANCO, 4.5)
    if boton != principal:
        sobre = BLANCO
    tinta = oscurecer_hasta(principal, BLANCO, 4.5)
    variables = {
        "--marca": principal,
        "--marca-boton": boton,
        "--marca-sobre": sobre,
        "--marca-tinta": tinta,
        "--marca-suave": mezclar(principal, BLANCO, 0.9),
        "--marca-borde": mezclar(principal, BLANCO, 0.6),
        "--acento": acento,
        "--acento-suave": mezclar(acento, BLANCO, 0.88),
    }
    titulos, texto = fuente_por_uso(visual, "títul", "titul"), fuente_por_uso(visual, "texto", "cuerpo")
    if titulos:
        variables["--fuente-titulos"] = f'"{titulos}", var(--fuente-sistema)'
    if texto:
        variables["--fuente-texto"] = f'"{texto}", var(--fuente-sistema)'
    return ":root {\n" + "".join(f"  {k}: {v};\n" for k, v in variables.items()) + "}\n"


def ruta_logo(raiz):
    try:
        visual = redes.cargar_visual(raiz)
    except redes.Error:
        return ""
    logos = visual.get("logos") or []
    logos = sorted(logos, key=lambda lg: ("oscuro" in str(lg.get("uso", "")).lower(), lg.get("clave") != "principal"))
    base = os.path.realpath(raiz)
    for lg in logos:
        ruta = os.path.realpath(os.path.join(raiz, str(lg.get("archivo", ""))))
        if ruta.startswith(base + os.sep) and os.path.splitext(ruta)[1].lower() in EXT_LOGO and os.path.isfile(ruta):
            return ruta
    return ""


# ---------- servidor ----------

class Manejador(BaseHTTPRequestHandler):
    server_version = "panel-redes"
    sys_version = ""

    def log_message(self, fmt, *args):  # silencio: la terminal es para la persona
        pass

    # respuesta
    def enviar(self, estado, cuerpo, tipo, extra=None):
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(cuerpo)

    def json(self, estado, datos):
        self.enviar(estado, json.dumps(datos, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def error(self, estado, mensaje):
        self.json(estado, {"error": mensaje})

    # seguridad
    def host_valido(self):
        puerto = self.server.server_address[1]
        return self.headers.get("Host", "") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}")

    def token_valido(self):
        return secrets.compare_digest(self.headers.get("X-Panel-Token", ""), self.server.token)

    # rutas
    def do_GET(self):
        if not self.host_valido():
            return self.error(421, "Host no permitido.")
        ruta = urlsplit(self.path).path
        raiz = self.server.raiz
        try:
            if ruta.startswith("/api/"):
                if not self.token_valido():
                    return self.error(401, "Falta la llave de esta sesión.")
                if ruta == "/api/tablero":
                    return self.json(200, construir_tablero(raiz))
                if ruta == "/api/version":
                    return self.json(200, {"version": version_global(raiz)})
                return self.error(404, "No existe.")
            if ruta == "/tema.css":
                return self.enviar(200, tema(raiz).encode("utf-8"), "text/css; charset=utf-8")
            if ruta == "/marca/logo":
                logo = ruta_logo(raiz)
                if not logo:
                    return self.error(404, "Sin logo.")
                with open(logo, "rb") as f:
                    return self.enviar(200, f.read(), TIPOS_ARCHIVO[os.path.splitext(logo)[1].lower()])
            return self.estatico(ruta)
        except (redes.Error, AccionError) as e:
            return self.error(500, str(e))

    do_HEAD = do_GET

    def do_POST(self):
        if not self.host_valido():
            return self.error(421, "Host no permitido.")
        if urlsplit(self.path).path != "/api/accion":
            return self.error(404, "No existe.")
        if not self.token_valido():
            return self.error(401, "Falta la llave de esta sesión.")
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self.error(415, "Se espera JSON.")
        try:
            largo = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            largo = -1
        if not 0 < largo <= MAX_CUERPO:
            return self.error(413, "Petición demasiado grande o vacía.")
        try:
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.error(400, "JSON inválido.")
        try:
            return self.json(200, aplicar_accion(self.server.raiz, cuerpo))
        except AccionError as e:
            return self.error(e.estado, str(e))
        except redes.Error as e:
            return self.error(400, str(e))

    def estatico(self, ruta):
        if ruta == "/":
            ruta = "/index.html"
        base = os.path.realpath(DIR_WEB)
        archivo = os.path.realpath(os.path.join(base, ruta.lstrip("/")))
        ext = os.path.splitext(archivo)[1].lower()
        if not archivo.startswith(base + os.sep) or ext not in TIPOS_ARCHIVO or not os.path.isfile(archivo):
            return self.error(404, "No existe.")
        with open(archivo, "rb") as f:
            return self.enviar(200, f.read(), TIPOS_ARCHIVO[ext])


class Servidor(HTTPServer):
    """Un hilo: las acciones capturan stdout de redes.py y no deben mezclarse."""

    def __init__(self, raiz, puerto, token):
        super().__init__(("127.0.0.1", puerto), Manejador)
        self.raiz, self.token = raiz, token


def crear_servidor(raiz, puerto=0, token=None):
    return Servidor(raiz, puerto, token or secrets.token_urlsafe(24))


def servir(raiz, puerto, abrir=True):
    try:
        srv = crear_servidor(raiz, puerto)
    except OSError:
        raise redes.Error(f"El puerto {puerto} está ocupado: quizá el panel ya está abierto en otra ventana. "
                          "Ciérrala o usa --puerto con otro número.")
    p = srv.server_address[1]
    url = f"http://127.0.0.1:{p}/#llave={srv.token}"
    marca = leer_marca(raiz)["nombre"]
    print(f"Panel de {marca} abierto.\n\n  {url}\n\n"
          "Ese enlace incluye la llave de esta sesión: no lo compartas. Mientras esta ventana siga abierta, "
          f"también puedes volver a http://127.0.0.1:{p} en el mismo navegador.\n"
          "Para cerrar el panel, cierra esta ventana o presiona Ctrl+C.", flush=True)
    if abrir:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
        print("\nPanel cerrado.")
