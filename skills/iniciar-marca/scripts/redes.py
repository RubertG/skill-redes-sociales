#!/usr/bin/env python3
"""redes.py: única herramienta que escribe las fichas de una marca.

Solo biblioteca estándar. Las skills llaman a este CLI; nadie más edita
`videos/` ni `publicaciones/`.

Variable de entorno REDES_HOY (AAAA-MM-DD): fija la fecha de hoy, solo para pruebas y simulaciones.

Formato de ficha: cabecera entre líneas `---` con `clave: valor` (valores
en JSON, que es YAML válido) y cuerpo libre en markdown debajo.
"""
import argparse
import csv
import json
import os
import re
import statistics
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import date, datetime, timedelta

VERSION = "0.9.2"

ESTADOS = ["entrada", "propuesto", "aprobado", "programado",
           "publicado", "archivado", "fallido"]
TRANSICIONES = {
    "entrada":    {"propuesto", "archivado"},
    "propuesto":  {"aprobado", "archivado"},
    "aprobado":   {"programado", "propuesto", "archivado"},
    "programado": {"publicado", "fallido", "aprobado", "archivado"},
    "fallido":    {"programado", "propuesto", "archivado"},
    "publicado":  {"archivado"},
    "archivado":  set(),
}
FORMATOS_PUB = ["video", "historia", "foto", "carrusel"]
IDEA_ESTADOS = ["nueva", "elegida", "convertida", "descartada", "archivada"]
IDEA_TRANS = {
    "nueva":      {"elegida", "convertida", "descartada", "archivada"},
    "elegida":    {"nueva", "convertida", "descartada", "archivada"},
    "convertida": {"archivada"},
    "descartada": {"archivada"},
    "archivada":  set(),
}
IDEA_FORMATOS = ["video", "historia", "foto", "carrusel", "otro"]
IDEA_ORIGENES = ["nicho", "propia", "evento", "bandeja", "otro"]
# tipo concreto de pieza -> (formato general, nombre para mostrar)
IDEA_TIPOS = {
    "reel": ("video", "Reel"), "short": ("video", "Short"), "video_corto": ("video", "Video corto"),
    "video_largo": ("video", "Video largo"), "historia": ("historia", "Historia"),
    "carrusel": ("carrusel", "Carrusel"), "foto": ("foto", "Foto"), "otro": ("otro", "Otro"),
}
# campo de la ficha -> opción del CLI
IDEA_DETALLE = {"tipo": "tipo", "duracion": "duracion", "descripcion": "descripcion", "desarrollo": "desarrollo",
                "remate": "remate", "que_grabar": "que_grabar", "texto_borrador": "texto"}
IDEA_PARA_ELEGIR = ["tipo", "descripcion", "gancho"]
CSV_CAB = ["fecha", "canal", "tipo", "de_donde_vino", "publicacion", "nota"]
PROGRAMADORES = {"zernio", "chrome", "manual", "otro-mcp"}
VENCIMIENTO_DEFECTO = 15


class Error(Exception):
    pass


# ---------- utilidades ----------

def hoy():
    """Fecha de hoy. REDES_HOY (AAAA-MM-DD) permite fijarla en pruebas."""
    v = os.environ.get("REDES_HOY")
    return date.fromisoformat(v) if v else date.today()


def encontrar_raiz(explicita=None):
    if explicita:
        return os.path.abspath(explicita)
    d = os.getcwd()
    while True:
        if os.path.isfile(os.path.join(d, "config", "marca.yaml")):
            return d
        padre = os.path.dirname(d)
        if padre == d:
            raise Error("No encuentro la raíz de la marca (falta config/marca.yaml). "
                        "Usa --raiz o ejecuta dentro del repo de la marca.")
        d = padre


def escribir_atomico(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ruta), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
        os.replace(tmp, ruta)
    except Exception:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def parsear_valor(txt):
    txt = txt.strip()
    if txt == "":
        return ""
    try:
        return json.loads(txt)
    except ValueError:
        pass
    if txt.startswith("[") and txt.endswith("]"):
        return [x.strip().strip("'\"") for x in txt[1:-1].split(",") if x.strip()]
    return txt.strip("'\"")


def leer_ficha(ruta):
    with open(ruta, encoding="utf-8") as f:
        lineas = f.read().split("\n")
    if not lineas or lineas[0].strip() != "---":
        raise Error(f"{ruta}: falta la cabecera '---'")
    datos, i = {}, 1
    while i < len(lineas) and lineas[i].strip() != "---":
        m = re.match(r"^([A-Za-z_][\w-]*):\s?(.*)$", lineas[i])
        if m:
            datos[m.group(1)] = parsear_valor(m.group(2))
        i += 1
    if i >= len(lineas):
        raise Error(f"{ruta}: cabecera sin cerrar")
    return datos, "\n".join(lineas[i + 1:])


def escribir_ficha(ruta, datos, cuerpo=""):
    cab = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in datos.items())
    escribir_atomico(ruta, f"---\n{cab}\n---\n{cuerpo.lstrip(chr(10))}" if cuerpo else f"---\n{cab}\n---\n")


def leer_plazo(raiz, clave, defecto):
    ruta = os.path.join(raiz, "config", "plazos.yaml")
    if os.path.isfile(ruta):
        with open(ruta, encoding="utf-8") as f:
            m = re.search(r"^\s*" + re.escape(clave) + r":\s*(\d+)", f.read(), re.M)
            if m:
                return int(m.group(1))
    return defecto


def leer_tope(raiz, nombre, defecto):
    """Lee `topes: { ideas: 10, ... }` de config/plazos.yaml."""
    ruta = os.path.join(raiz, "config", "plazos.yaml")
    if os.path.isfile(ruta):
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                if linea.strip().startswith("topes:"):
                    m = re.search(re.escape(nombre) + r":\s*(\d+)", linea)
                    if m:
                        return int(m.group(1))
    return defecto


def plazo_vencimiento(raiz):
    return leer_plazo(raiz, "vencimiento_aprobado_dias", VENCIMIENTO_DEFECTO)


def validar_fecha(txt, campo):
    try:
        datetime.fromisoformat(txt)
    except (ValueError, TypeError):
        raise Error(f"{campo} debe ser AAAA-MM-DD o AAAA-MM-DDTHH:MM, recibí: {txt!r}")
    return txt


def lista(txt):
    return [x.strip().lstrip("#") for x in txt.split(",") if x.strip()] if txt else []


# ---------- atributos de video definidos por la marca ----------

def cargar_atributos(raiz):
    """Lee config/atributos.json: lo que cada marca quiere registrar de un video
    (p. ej. música para una banda; permisos y datos del inmueble para una inmobiliaria).
    Formato: {"atributos": [{"clave", "pregunta", "opciones"?, "obligatorio"?, "avisos"?}]}"""
    ruta = os.path.join(raiz, "config", "atributos.json")
    if not os.path.isfile(ruta):
        return []
    try:
        with open(ruta, encoding="utf-8") as f:
            lista_ = json.load(f).get("atributos", [])
    except ValueError as e:
        raise Error(f"config/atributos.json no es un JSON válido: {e}")
    for x in lista_:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", x.get("clave", "")):
            raise Error(f"config/atributos.json: clave inválida {x.get('clave')!r} (minúsculas, números y _)")
    return lista_


def resolver_atributos(raiz, pares, completo=True):
    """Convierte ['clave=valor', ...] en dict validado contra la definición de la marca."""
    definidos = {x["clave"]: x for x in cargar_atributos(raiz)}
    dado = {}
    for par in pares or []:
        if "=" not in par:
            raise Error(f"--attr espera CLAVE=VALOR, recibí: {par!r}")
        k, v = par.split("=", 1)
        k, v = k.strip(), v.strip()
        if not definidos:
            raise Error("Esta marca no define atributos de video (falta config/atributos.json).")
        if k not in definidos:
            raise Error(f"Atributo desconocido {k!r}. Definidos: {', '.join(sorted(definidos))}")
        ops = definidos[k].get("opciones")
        if ops and v not in ops:
            raise Error(f"{k} debe ser uno de {ops}, recibí {v!r}")
        dado[k] = v
    faltan = [k for k, x in definidos.items() if x.get("obligatorio") and k not in dado] if completo else []
    if faltan:
        raise Error("Faltan atributos obligatorios: " + ", ".join(faltan))
    for k, v in dado.items():
        aviso = (definidos[k].get("avisos") or {}).get(v)
        if aviso:
            print(f"Aviso ({k}={v}): {aviso}", file=sys.stderr)
    return dado


def bloqueos(raiz, video):
    """Atributos del video cuyo valor la marca marcó como bloqueante (`bloquea`)."""
    out = []
    for x in cargar_atributos(raiz):
        v = (video.get("atributos") or {}).get(x["clave"])
        if v is not None and v in (x.get("bloquea") or []):
            out.append(f"{x['clave']}={v}")
    return out


# ---------- acceso a fichas ----------

def dir_videos(raiz):
    return os.path.join(raiz, "videos")


def dir_pubs(raiz):
    return os.path.join(raiz, "publicaciones")


def resolver(directorio, ref, etiqueta, plural):
    if not os.path.isdir(directorio):
        raise Error(f"No hay {plural} todavía.")
    nombres = [n[:-3] for n in os.listdir(directorio) if n.endswith(".md")]
    if ref in nombres:
        return ref
    coinc = [n for n in nombres if n.startswith(ref)]
    m = re.fullmatch(r"([0-9a-f]{6,})-([a-z0-9_]+)", ref)
    if not coinc and m:  # forma corta que muestra `listar`: <prefijo-del-video>-<red>
        coinc = [n for n in nombres if n.startswith(m.group(1)) and n.endswith("-" + m.group(2))]
    if len(coinc) == 1 and len(ref) >= 6:
        return coinc[0]
    if len(coinc) > 1:
        raise Error(f"'{ref}' es ambiguo en {plural}: {', '.join(c[:8] + ('-' + c.rsplit('-', 1)[1] if etiqueta != 'video' else '') for c in coinc[:5])}. Agrega la red (ej. {ref[:8]}-instagram).")
    raise Error(f"No existe {etiqueta} '{ref}'.")


def cargar_video(raiz, ref):
    vid = resolver(dir_videos(raiz), ref, "video", "videos")
    ruta = os.path.join(dir_videos(raiz), vid + ".md")
    datos, cuerpo = leer_ficha(ruta)
    return ruta, datos, cuerpo


def cargar_pub(raiz, ref):
    pid = resolver(dir_pubs(raiz), ref, "publicación", "publicaciones")
    ruta = os.path.join(dir_pubs(raiz), pid + ".md")
    datos, cuerpo = leer_ficha(ruta)
    return ruta, datos, cuerpo


def todas_pubs(raiz):
    d = dir_pubs(raiz)
    if not os.path.isdir(d):
        return []
    out = []
    for n in sorted(os.listdir(d)):
        if n.endswith(".md"):
            ruta = os.path.join(d, n)
            datos, cuerpo = leer_ficha(ruta)
            out.append((ruta, datos, cuerpo))
    return out


def anotar(datos, texto):
    datos.setdefault("historial", []).append(f"{hoy().isoformat()} {texto}")


_frase_web = threading.local()


def normalizar_frase(texto):
    return " ".join((texto or "").split()).lower()


@contextmanager
def con_frase(frase):
    """Confirmación escrita en el panel (WEB-81) en lugar de la terminal.

    Solo la usa panel.py, que únicamente arranca desde una terminal interactiva de la
    persona y exige el token de sesión que muestra esa terminal. Mientras está activa,
    confirmar_persona compara con `frase` y nunca pide nada por teclado.
    """
    anterior = getattr(_frase_web, "valor", None)
    _frase_web.valor = frase or ""
    try:
        yield
    finally:
        _frase_web.valor = anterior


def confirmar_persona(frase, que):
    """Pide a la persona que escriba `frase` en una terminal interactiva.

    Claude ejecuta el script sin terminal (stdin no es un TTY), así que no puede
    dar este paso por la persona. Es una barrera contra aprobaciones dadas por
    error o en nombre de otro, no una firma criptográfica.
    """
    dada = getattr(_frase_web, "valor", None)
    if dada is not None:
        if normalizar_frase(dada) != frase.lower():
            raise Error(f"{que}. Para confirmar, escribe exactamente: {frase}")
        return
    if not sys.stdin.isatty():
        raise Error(f"{que} lo confirma la persona dueña de la marca, no Claude. "
                    "Pídele que corra este mismo comando en su propia terminal y escriba la frase que se le pide.")
    print(f"{que}. Para confirmar, escribe exactamente: {frase}", file=sys.stderr)
    try:
        escrito = input("> ")
    except EOFError:
        escrito = ""
    if normalizar_frase(escrito) != frase.lower():
        raise Error("La frase no coincide; no se confirmó nada.")


# ---------- comandos ----------

def cmd_video_nuevo(raiz, a):
    atributos = resolver_atributos(raiz, a.attr)
    evento_id = ""
    if a.evento:
        evento_id = resolver(dir_eventos(raiz), a.evento, "evento", "eventos")
    vid = str(uuid.uuid4())
    datos = {
        "id": vid, "descripcion": a.descripcion, "idea_central": a.idea_central or "",
        "origen": a.origen or "", "drive_url": a.drive_url or "",
        "ruta_local": a.ruta_local or "", "evento_id": evento_id,
        "atributos": atributos, "aptitud": "pendiente", "aptitud_fecha": "", "aptitud_por": "",
        "creado": hoy().isoformat(),
    }
    escribir_ficha(os.path.join(dir_videos(raiz), vid + ".md"), datos)
    print(vid)


def cmd_video_aptitud(raiz, a):
    ruta, datos, cuerpo = cargar_video(raiz, a.video)
    if a.firmar:
        if not a.por:
            raise Error("Indica quién confirma con --por NOMBRE (la persona dueña de la marca, no Claude).")
        bloq = bloqueos(raiz, datos)
        if bloq:
            raise Error("No se puede firmar: " + ", ".join(bloq) + ". Corrige el video o cambia el atributo con video-atributo.")
        confirmar_persona(f"firmo {datos['id'][:8]}", f"{a.por} firma que el video \"{datos.get('descripcion', '')}\" se puede publicar")
        datos["aptitud"], datos["aptitud_fecha"], datos["aptitud_por"] = "firmada", hoy().isoformat(), a.por
    else:
        datos["aptitud"], datos["aptitud_fecha"], datos["aptitud_por"] = "pendiente", "", ""
    if a.nota:
        cuerpo = (cuerpo + f"\nAptitud {hoy().isoformat()}: {a.nota}\n").lstrip("\n")
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} aptitud={datos['aptitud']}")


# Campos de texto del video que se corrigen con video-editar. No reabren la aptitud: son datos
# internos (qué es el video y dónde está). Lo que sí la reabre es cambiar atributos (video-atributo).
CAMPOS_VIDEO = ["descripcion", "idea_central", "origen", "ruta_local", "drive_url"]


def cmd_video_editar(raiz, a):
    ruta, datos, cuerpo = cargar_video(raiz, a.video)
    cambios = []
    for campo in CAMPOS_VIDEO:
        v = getattr(a, campo, None)
        if v is None:
            continue
        if campo == "descripcion" and not v.strip():
            raise Error("La descripción no puede quedar vacía.")
        datos[campo] = v
        cambios.append(campo)
    if a.evento is not None:
        datos["evento_id"] = resolver(dir_eventos(raiz), a.evento, "evento", "eventos") if a.evento else ""
        cambios.append("evento_id")
    if not cambios:
        raise Error("No indicaste ningún campo para editar.")
    anotar(datos, "editado: " + ", ".join(cambios))
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} editado: {', '.join(cambios)}")


def cmd_video_atributo(raiz, a):
    ruta, datos, cuerpo = cargar_video(raiz, a.video)
    nuevos = resolver_atributos(raiz, a.attr, completo=False)
    if not nuevos:
        raise Error("Indica al menos un --attr CLAVE=VALOR.")
    datos.setdefault("atributos", {}).update(nuevos)
    reabre = datos.get("aptitud") == "firmada"
    if reabre:
        datos["aptitud"], datos["aptitud_fecha"], datos["aptitud_por"] = "pendiente", "", ""
        cuerpo = (cuerpo + f"\nAtributos cambiados {hoy().isoformat()}: {', '.join(f'{k}={v}' for k, v in nuevos.items())}. La aptitud vuelve a pendiente.\n").lstrip("\n")
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} atributos actualizados" + ("; la aptitud vuelve a pendiente, hay que firmarla de nuevo" if reabre else ""))


def cmd_pub_nueva(raiz, a):
    _, video, _ = cargar_video(raiz, a.video)
    red = a.red.lower()
    if not re.fullmatch(r"[a-z0-9_]+", red):
        raise Error("red inválida (usa minúsculas, ej. instagram)")
    pid = f"{video['id']}-{red}"
    ruta = os.path.join(dir_pubs(raiz), pid + ".md")
    if os.path.exists(ruta):
        raise Error(f"Ya existe la publicación {pid}.")
    if a.programador and a.programador not in PROGRAMADORES:
        raise Error(f"programador debe ser uno de {sorted(PROGRAMADORES)}")
    datos = {
        "id": pid, "video_id": video["id"], "red": red, "formato": a.formato, "estado": "entrada",
        "titulo": a.titulo or "", "texto_pantalla": a.texto_en_pantalla or "", "caption": a.caption or "", "hashtags": lista(a.hashtags),
        "fecha_sugerida": validar_fecha(a.fecha_sugerida, "fecha_sugerida") if a.fecha_sugerida else "",
        "fecha_programada": "", "programador": a.programador or "", "programador_id": "",
        "post_id": "", "calendario_evento_id": "", "aprobado_en": "", "publicado_en": "", "metricas": {},
        "historial": [],
    }
    anotar(datos, "creada en entrada")
    escribir_ficha(ruta, datos)
    print(pid)


CAMPOS_EDITABLES = {"formato", "titulo", "texto_pantalla", "caption", "hashtags", "fecha_sugerida", "fecha_programada",
                    "programador", "programador_id", "post_id", "calendario_evento_id"}


def cmd_pub_editar(raiz, a):
    ruta, datos, cuerpo = cargar_pub(raiz, a.pub)
    cambios = []
    for campo in CAMPOS_EDITABLES:
        v = getattr(a, campo, None)
        if v is None:
            continue
        if campo == "hashtags":
            v = lista(v)
        elif campo in ("fecha_sugerida", "fecha_programada") and v != "":
            validar_fecha(v, campo)
        elif campo == "formato" and v not in FORMATOS_PUB:
            raise Error(f"formato debe ser uno de {FORMATOS_PUB}")
        elif campo == "programador" and v and v not in PROGRAMADORES:
            raise Error(f"programador debe ser uno de {sorted(PROGRAMADORES)}")
        datos[campo] = v
        cambios.append(campo)
    if not cambios:
        raise Error("No indicaste ningún campo para editar.")
    anotar(datos, "editada: " + ", ".join(sorted(cambios)))
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} editada: {', '.join(sorted(cambios))}")


def comprobar_entrada(raiz, datos, destino, motivo=""):
    """Reglas de entrada a un estado. Lanza Error si no se cumplen."""
    _, video, _ = cargar_video(raiz, datos["video_id"])
    if destino == "propuesto" and not datos.get("caption") and datos.get("formato") != "historia":
        raise Error("Para proponer hace falta un caption (las historias no lo necesitan).")
    if destino == "propuesto" and datos.get("red") == "youtube" and not datos.get("titulo"):
        raise Error("YouTube exige título: agrégalo con pub-editar --titulo.")
    if destino in ("aprobado", "programado"):
        bloq = bloqueos(raiz, video)
        if bloq:
            raise Error("El video tiene atributos que bloquean la publicación: " + ", ".join(bloq) + ".")
    if destino == "aprobado" and video.get("aptitud") != "firmada":
        raise Error("El video no tiene la aptitud firmada. Fírmala con video-aptitud --firmar --por NOMBRE.")
    if destino == "publicado":
        if not datos.get("fecha_programada"):
            raise Error("No se puede marcar publicado sin fecha_programada.")
        if not datos.get("post_id") and not motivo:
            raise Error("Para marcar publicado hace falta el enlace o id (pub-editar --post-id) o un --motivo que diga quién lo confirmó.")
    if destino == "programado":
        if not datos.get("fecha_programada"):
            raise Error("No se puede programar sin fecha_programada.")
        if not datos.get("programador"):
            raise Error("No se puede programar sin indicar el programador (zernio, chrome, manual, otro-mcp).")


def fecha_publicacion(txt):
    """Fecha real en que salió la publicación: la indicada o hoy. No puede ser futura."""
    if not txt:
        return hoy().isoformat()
    validar_fecha(txt, "fecha")
    if datetime.fromisoformat(txt).date() > hoy():
        raise Error(f"La fecha de publicación {txt} es futura: si aún no salió, sigue en programado.")
    return txt


def desfase_texto(dias, programada):
    if dias == 0:
        return ""
    cuando = "después" if dias > 0 else "antes"
    n = abs(dias)
    return f"salió {n} día{'s' if n != 1 else ''} {cuando} de lo programado ({programada})"


def cambiar_estado(raiz, ruta, datos, cuerpo, destino, motivo="", verificar=True, fecha=""):
    """Cambia el estado. Devuelve un aviso (texto) si lo hay, o cadena vacía."""
    actual = datos["estado"]
    if destino not in ESTADOS:
        raise Error(f"Estado desconocido: {destino}")
    if destino not in TRANSICIONES[actual]:
        permitidos = ", ".join(sorted(TRANSICIONES[actual])) or "ninguno"
        raise Error(f"No se puede pasar de {actual} a {destino}. Desde {actual}: {permitidos}.")
    if fecha and destino != "publicado":
        raise Error("--fecha solo se usa al marcar publicado.")
    if verificar:
        comprobar_entrada(raiz, datos, destino, motivo)
    publicado_en = fecha_publicacion(fecha) if destino == "publicado" else ""
    if verificar and destino == "aprobado" and actual == "propuesto":
        confirmar_persona(f"apruebo {id_corto(datos)}", f"Aprobar la publicación {id_corto(datos)} en {datos['red']}")
    if verificar and destino == "publicado" and not datos.get("post_id"):
        confirmar_persona(f"salio {id_corto(datos)}", f"Confirmar que {id_corto(datos)} ya salió en {datos['red']} (no hay enlace)")
    aviso = ""
    datos["estado"] = destino
    if destino == "aprobado":
        datos["aprobado_en"] = hoy().isoformat()
    elif destino in ("propuesto", "entrada"):
        datos["aprobado_en"] = ""
    elif destino == "publicado":
        datos["publicado_en"] = publicado_en
        programada = datos.get("fecha_programada", "")
        if programada:
            dias = (datetime.fromisoformat(publicado_en).date() - datetime.fromisoformat(programada).date()).days
            datos["desfase_dias"] = dias
            aviso = desfase_texto(dias, programada)
    nota = "; ".join(x for x in (motivo, aviso) if x)
    anotar(datos, f"{actual} -> {destino}" + (f" ({nota})" if nota else ""))
    escribir_ficha(ruta, datos, cuerpo)
    return aviso


def cmd_pub_estado(raiz, a):
    ruta, datos, cuerpo = cargar_pub(raiz, a.pub)
    aviso = cambiar_estado(raiz, ruta, datos, cuerpo, a.estado, a.motivo or "", fecha=a.fecha or "")
    print(f"{datos['id']} -> {a.estado}" + (f" ({datos['publicado_en']})" if a.estado == "publicado" else ""))
    if aviso:
        print(f"Aviso: {aviso}")


def id_corto(d):
    return f"{d['video_id'][:8]}-{d['red']}"


def desc_video(raiz, vid, ancho=34):
    try:
        t = cargar_video(raiz, vid)[1].get("descripcion", "")
    except Error:
        t = "(video no encontrado)"
    return t if len(t) <= ancho else t[:ancho - 1] + "…"


def cmd_listar(raiz, a):
    filas = []
    for _, d, _ in todas_pubs(raiz):
        if a.estado and d["estado"] != a.estado:
            continue
        if a.red and d["red"] != a.red:
            continue
        filas.append(d)
    filas.sort(key=lambda d: (d.get("fecha_programada") or d.get("fecha_sugerida") or "9999", d["id"]))
    if a.json:
        print(json.dumps(filas, ensure_ascii=False, indent=2))
        return
    if not filas:
        print("(sin publicaciones)")
    for d in filas:
        f = d.get("fecha_programada") or d.get("fecha_sugerida") or "sin fecha"
        print(f"{id_corto(d):<19} {d['estado']:<10} {d.get('formato', 'video'):<9} {f:<16} {d.get('programador') or '-':<7} {desc_video(raiz, d['video_id'])}")


def cmd_atributos(raiz, a):
    print(json.dumps({"atributos": cargar_atributos(raiz)}, ensure_ascii=False, indent=2))


def cmd_video_listar(raiz, a):
    d = dir_videos(raiz)
    if not os.path.isdir(d):
        print("(sin videos)")
        return
    pubs = [x[1] for x in todas_pubs(raiz)]
    n = 0
    for nombre in sorted(os.listdir(d)):
        if not nombre.endswith(".md"):
            continue
        v = leer_ficha(os.path.join(d, nombre))[0]
        redes_v = [p["red"] + ":" + p["estado"] for p in pubs if p["video_id"] == v["id"]]
        if a.sin_publicar and redes_v:
            continue
        n += 1
        desc = v["descripcion"] if len(v["descripcion"]) <= 34 else v["descripcion"][:33] + "…"
        attrs = " ".join(f"{k}={x}" for k, x in (v.get("atributos") or {}).items()) or "-"
        print(f"{v['id'][:8]:<9} aptitud={v['aptitud']:<9} {desc:<34} {attrs} | {', '.join(redes_v) or 'sin publicaciones'}")
    if n == 0:
        print("(sin videos)")


def cmd_vencer(raiz, a):
    limite = plazo_vencimiento(raiz)
    vencidas = []
    for ruta, datos, cuerpo in todas_pubs(raiz):
        if datos["estado"] != "aprobado" or not datos.get("aprobado_en"):
            continue
        edad = (hoy() - date.fromisoformat(datos["aprobado_en"][:10])).days
        if edad >= limite:
            vencidas.append(f"{id_corto(datos)}  {desc_video(raiz, datos['video_id'])}  (aprobado hace {edad} días)")
            if not a.dry_run:
                cambiar_estado(raiz, ruta, datos, cuerpo, "propuesto", f"aprobado vencido a {edad} días", verificar=False)
    verbo = "vencerían" if a.dry_run else "vencidas"
    print(f"{len(vencidas)} {verbo} (límite {limite} días)")
    for v in vencidas:
        print(" ", v)


def cmd_validar(raiz, a):
    problemas, avisos = [], []
    ahora = hoy()
    for _, d, _ in todas_pubs(raiz):
        pid = d.get("id", "?")
        if d.get("estado") not in ESTADOS:
            problemas.append(f"{pid}: estado inválido {d.get('estado')!r}")
            continue
        try:
            _, video, _ = cargar_video(raiz, d.get("video_id", ""))
        except Error:
            problemas.append(f"{pid}: el video {d.get('video_id')!r} no existe")
            continue
        et = id_corto(d)
        if d["estado"] in ("aprobado", "programado", "publicado") and video.get("aptitud") != "firmada":
            problemas.append(f"{et}: {d['estado']} sin aptitud firmada en el video")
        if d["estado"] in ("aprobado", "programado") and bloqueos(raiz, video):
            problemas.append(f"{et}: {d['estado']} con atributos bloqueantes ({', '.join(bloqueos(raiz, video))})")
        if d["estado"] in ("programado", "publicado") and not d.get("fecha_programada"):
            problemas.append(f"{et}: {d['estado']} sin fecha_programada")
        if d["estado"] == "programado" and not d.get("programador"):
            problemas.append(f"{et}: programado sin programador")
        if d["estado"] == "aprobado" and not d.get("aprobado_en"):
            problemas.append(f"{et}: aprobado sin aprobado_en (no podrá vencer)")
        # avisos: no rompen reglas, pero piden atención
        if d["estado"] == "programado" and d.get("fecha_programada"):
            try:
                atraso = (ahora - datetime.fromisoformat(d["fecha_programada"]).date()).days
            except ValueError:
                atraso = 0
            if atraso > 0:
                avisos.append(f"{et}: programada hace {atraso} días y sigue sin publicarse; confirma si ya salió")
        if d["estado"] in ("propuesto", "aprobado") and d.get("fecha_sugerida"):
            try:
                if datetime.fromisoformat(d["fecha_sugerida"]).date() < ahora:
                    avisos.append(f"{et}: la fecha sugerida ({d['fecha_sugerida'][:10]}) ya pasó; replanifica")
            except ValueError:
                pass
    pub_ids = {d.get("id") for _, d, _ in todas_pubs(raiz)}
    cerca = leer_plazo(raiz, "aviso_espacio_dias", AVISO_ESPACIO_DIAS)
    for _, d, _ in todos_espacios(raiz):
        et = f"espacio {d.get('id', '?')[:8]} ({d.get('titulo', '')})"
        if d.get("estado") not in ESPACIO_ESTADOS:
            problemas.append(f"{et}: estado inválido {d.get('estado')!r}")
            continue
        if d["estado"] == "cubierto" and d.get("pub_id") not in pub_ids:
            problemas.append(f"{et}: cubierto por {d.get('pub_id')!r}, que no existe")
        if d["estado"] == "abierto":
            try:
                faltan = (datetime.fromisoformat(d["fecha"]).date() - ahora).days
            except (ValueError, KeyError):
                problemas.append(f"{et}: fecha inválida {d.get('fecha')!r}")
                continue
            if faltan < 0:
                avisos.append(f"{et}: la fecha ({d['fecha'][:10]}) ya pasó sin material; cancélalo o muévelo")
            elif faltan <= cerca:
                avisos.append(f"{et}: faltan {faltan} días y sigue sin material")
    if avisos:
        print(f"{len(avisos)} aviso(s):")
        for x in avisos:
            print(" ~", x)
    if problemas:
        print(f"{len(problemas)} problema(s):")
        for x in problemas:
            print(" -", x)
        sys.exit(1)
    if not avisos:
        print("Todo en orden.")



# ---------- ideas ----------

def dir_ideas(raiz):
    return os.path.join(raiz, "ideas")


def todas_ideas(raiz):
    d = dir_ideas(raiz)
    if not os.path.isdir(d):
        return []
    return [(os.path.join(d, n), *leer_ficha(os.path.join(d, n))) for n in sorted(os.listdir(d)) if n.endswith(".md")]


def cmd_idea_nueva(raiz, a):
    vivas = [d for _, d, _ in todas_ideas(raiz) if d["estado"] in ("nueva", "elegida")]
    tope = leer_tope(raiz, "ideas", 10)
    if len(vivas) >= tope:
        raise Error(f"Ya hay {len(vivas)} ideas vivas (tope {tope}). Elige, convierte o poda alguna antes (poda-listar).")
    iid = str(uuid.uuid4())
    formato = a.formato or (IDEA_TIPOS[a.tipo][0] if a.tipo else "video")
    datos = {
        "id": iid, "titulo": a.titulo, "formato": formato, "origen": a.origen, "pilar": a.pilar or "",
        "referencia_url": a.referencia_url or "", "gancho": a.gancho or "", "resumen": a.resumen or "",
        **{campo: getattr(a, opcion) or "" for campo, opcion in IDEA_DETALLE.items()},
        "estado": "nueva", "creada": hoy().isoformat(), "video_id": "",
    }
    escribir_ficha(os.path.join(dir_ideas(raiz), iid + ".md"), datos)
    print(iid)


IDEA_EDITABLES = {"titulo": "titulo", "formato": "formato", "pilar": "pilar", "referencia_url": "referencia_url",
                  "gancho": "gancho", "resumen": "resumen", **IDEA_DETALLE}


def cmd_idea_editar(raiz, a):
    iid = resolver(dir_ideas(raiz), a.idea, "idea", "ideas")
    ruta = os.path.join(dir_ideas(raiz), iid + ".md")
    datos, cuerpo = leer_ficha(ruta)
    cambios = sorted(campo for campo, opcion in IDEA_EDITABLES.items() if getattr(a, opcion) is not None)
    if not cambios:
        raise Error("No indicaste ningún campo para editar.")
    for campo in cambios:
        datos[campo] = getattr(a, IDEA_EDITABLES[campo])
    if a.tipo and a.formato is None:
        datos["formato"] = IDEA_TIPOS[a.tipo][0]
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} editada: {', '.join(cambios)}")


def cmd_idea_listar(raiz, a):
    filas = [d for _, d, _ in todas_ideas(raiz) if (a.todas or d["estado"] in ("nueva", "elegida")) and (not a.estado or d["estado"] == a.estado)]
    if a.json:
        print(json.dumps(filas, ensure_ascii=False, indent=2))
        return
    if not filas:
        print("(sin ideas)")
    for d in filas:
        print(f"{d['id'][:8]}  {d['estado']:<10} {d.get('tipo') or d['formato']:<11} {d['origen']:<7} {d['creada']}  {d['titulo']}")


def cmd_idea_estado(raiz, a):
    iid = resolver(dir_ideas(raiz), a.idea, "idea", "ideas")
    ruta = os.path.join(dir_ideas(raiz), iid + ".md")
    datos, cuerpo = leer_ficha(ruta)
    if a.estado not in IDEA_TRANS[datos["estado"]]:
        permitidos = ", ".join(sorted(IDEA_TRANS[datos["estado"]])) or "ninguno"
        raise Error(f"No se puede pasar de {datos['estado']} a {a.estado}. Desde {datos['estado']}: {permitidos}.")
    if a.estado == "convertida":
        if not a.video:
            raise Error("Para marcar convertida indica el video con --video.")
        datos["video_id"] = cargar_video(raiz, a.video)[1]["id"]
    if a.estado == "elegida":
        faltan = [c for c in IDEA_PARA_ELEGIR if not datos.get(c)]
        if faltan:
            raise Error("Para elegir una idea tiene que estar lista para producir; falta: " + ", ".join(faltan) +
                        ". Complétala con idea-editar " + " ".join("--" + c for c in faltan) + ".")
    datos["estado"] = a.estado
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} -> {a.estado}")


# ---------- eventos ----------

def dir_eventos(raiz):
    return os.path.join(raiz, "eventos")


def todos_eventos(raiz):
    d = dir_eventos(raiz)
    if not os.path.isdir(d):
        return []
    return [(os.path.join(d, n), *leer_ficha(os.path.join(d, n))) for n in sorted(os.listdir(d)) if n.endswith(".md")]


def cmd_evento_nuevo(raiz, a):
    validar_fecha(a.fecha, "fecha")
    eid = str(uuid.uuid4())
    datos = {"id": eid, "titulo": a.titulo, "fecha": a.fecha, "tipo": a.tipo or "", "lugar": a.lugar or "",
             "nota": a.nota or "", "estado": "activo", "creado": hoy().isoformat()}
    escribir_ficha(os.path.join(dir_eventos(raiz), eid + ".md"), datos)
    print(eid)


def cmd_evento_listar(raiz, a):
    ahora = hoy()
    filas = []
    for _, d, _ in todos_eventos(raiz):
        f = datetime.fromisoformat(d["fecha"]).date()
        if not a.todos:
            if d["estado"] != "activo" or f < ahora:
                continue
            if a.dias is not None and (f - ahora).days > a.dias:
                continue
        filas.append(d)
    filas.sort(key=lambda d: d["fecha"])
    if a.json:
        print(json.dumps(filas, ensure_ascii=False, indent=2))
        return
    if not filas:
        print("(sin eventos)")
    for d in filas:
        extra = f" · {d['lugar']}" if d["lugar"] else ""
        print(f"{d['id'][:8]}  {d['fecha']:<16} {d['estado']:<9} {d['titulo']}{extra}")


def cmd_evento_estado(raiz, a):
    eid = resolver(dir_eventos(raiz), a.evento, "evento", "eventos")
    ruta = os.path.join(dir_eventos(raiz), eid + ".md")
    datos, cuerpo = leer_ficha(ruta)
    datos["estado"] = a.estado
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} -> {a.estado}")


# ---------- espacios (lo planificado que aún no tiene publicación) ----------

ESPACIO_ESTADOS = ["abierto", "cubierto", "cancelado"]
AVISO_ESPACIO_DIAS = 3
CAMPOS_ESPACIO = {"fecha", "red", "formato", "titulo", "nota", "calendario_evento_id"}


def dir_espacios(raiz):
    return os.path.join(raiz, "espacios")


def todos_espacios(raiz):
    d = dir_espacios(raiz)
    if not os.path.isdir(d):
        return []
    return [(os.path.join(d, n), *leer_ficha(os.path.join(d, n))) for n in sorted(os.listdir(d)) if n.endswith(".md")]


def cargar_espacio(raiz, ref):
    eid = resolver(dir_espacios(raiz), ref, "espacio", "espacios")
    ruta = os.path.join(dir_espacios(raiz), eid + ".md")
    datos, cuerpo = leer_ficha(ruta)
    return ruta, datos, cuerpo


def validar_red(red):
    red = red.lower()
    if not re.fullmatch(r"[a-z0-9_]+", red):
        raise Error("red inválida (usa minúsculas, ej. instagram)")
    return red


def cmd_espacio_nuevo(raiz, a):
    validar_fecha(a.fecha, "fecha")
    idea_id = resolver(dir_ideas(raiz), a.idea, "idea", "ideas") if a.idea else ""
    evento_id = resolver(dir_eventos(raiz), a.evento, "evento", "eventos") if a.evento else ""
    eid = str(uuid.uuid4())
    datos = {"id": eid, "fecha": a.fecha, "red": validar_red(a.red), "formato": a.formato, "titulo": a.titulo,
             "idea_id": idea_id, "evento_id": evento_id, "nota": a.nota or "", "estado": "abierto",
             "pub_id": "", "calendario_evento_id": "", "creado": hoy().isoformat(), "historial": []}
    anotar(datos, "creado abierto")
    escribir_ficha(os.path.join(dir_espacios(raiz), eid + ".md"), datos)
    print(eid)


def cmd_espacio_listar(raiz, a):
    ahora = hoy()
    filas = []
    for _, d, _ in todos_espacios(raiz):
        if a.estado and d["estado"] != a.estado:
            continue
        if not a.todos and not a.estado and d["estado"] != "abierto":
            continue
        if a.dias is not None and (datetime.fromisoformat(d["fecha"]).date() - ahora).days > a.dias:
            continue
        filas.append(d)
    filas.sort(key=lambda d: (d["fecha"], d["id"]))
    if a.json:
        print(json.dumps(filas, ensure_ascii=False, indent=2))
        return
    if not filas:
        print("(sin espacios)")
    for d in filas:
        extra = f" · cubierto por {d['pub_id']}" if d.get("pub_id") else ""
        print(f"{d['id'][:8]}  {d['fecha']:<16} {d['estado']:<9} {d['red']:<10} {d['formato']:<9} {d['titulo']}{extra}")


def cmd_espacio_editar(raiz, a):
    ruta, datos, cuerpo = cargar_espacio(raiz, a.espacio)
    cambios = []
    for campo in sorted(CAMPOS_ESPACIO):
        v = getattr(a, campo, None)
        if v is None:
            continue
        if campo == "fecha":
            validar_fecha(v, "fecha")
        elif campo == "red":
            v = validar_red(v)
        elif campo == "formato" and v not in FORMATOS_PUB:
            raise Error(f"formato debe ser uno de {FORMATOS_PUB}")
        datos[campo] = v
        cambios.append(campo)
    if not cambios:
        raise Error("No indicaste ningún campo para editar.")
    anotar(datos, "editado: " + ", ".join(cambios))
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} editado: {', '.join(cambios)}")


def cmd_espacio_estado(raiz, a):
    ruta, datos, cuerpo = cargar_espacio(raiz, a.espacio)
    actual = datos["estado"]
    if a.estado == actual:
        raise Error(f"El espacio ya está {actual}.")
    if actual == "cubierto" and a.estado == "cancelado":
        raise Error(f"El espacio está cubierto por {datos['pub_id']}. Descúbrelo primero (espacio-estado ... abierto) "
                    "o archiva la publicación.")
    if actual == "cubierto":
        anotar(datos, f"descubierto (era {datos['pub_id']})")
        datos["pub_id"] = ""
    datos["estado"] = a.estado
    anotar(datos, f"{actual} -> {a.estado}" + (f" ({a.motivo})" if a.motivo else ""))
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} -> {a.estado}")


def cmd_espacio_cubrir(raiz, a):
    ruta, datos, cuerpo = cargar_espacio(raiz, a.espacio)
    pruta, pub, pcuerpo = cargar_pub(raiz, a.pub)
    if datos["estado"] != "abierto":
        raise Error(f"Solo se cubre un espacio abierto; este está {datos['estado']}.")
    if pub["red"] != datos["red"]:
        raise Error(f"La red no coincide: el espacio es de {datos['red']} y la publicación de {pub['red']}.")
    for _, otro, _ in todos_espacios(raiz):
        if otro["id"] != datos["id"] and otro.get("estado") == "cubierto" and otro.get("pub_id") == pub["id"]:
            raise Error(f"La publicación {pub['id']} ya cubre el espacio {otro['id'][:8]}.")
    if datos.get("calendario_evento_id") and not pub.get("calendario_evento_id"):
        pub["calendario_evento_id"] = datos["calendario_evento_id"]
        datos["calendario_evento_id"] = ""
        anotar(pub, "recibe el evento del calendario del espacio " + datos["id"][:8])
    if not pub.get("fecha_sugerida") and not pub.get("fecha_programada"):
        pub["fecha_sugerida"] = datos["fecha"]
        anotar(pub, "fecha sugerida tomada del espacio " + datos["id"][:8])
    pub.setdefault("calendario_evento_id", "")
    escribir_ficha(pruta, pub, pcuerpo)
    datos["estado"], datos["pub_id"] = "cubierto", pub["id"]
    anotar(datos, f"abierto -> cubierto por {pub['id']}")
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} cubierto por {pub['id']}")


# ---------- calendario ----------

SIGLAS_RED = {"instagram": "IG", "tiktok": "TT", "facebook": "FB", "youtube": "YT"}


def leer_zona(raiz):
    with open(os.path.join(raiz, "config", "marca.yaml"), encoding="utf-8") as f:
        m = re.search(r"^zona:\s*([^\s#]+)", f.read(), re.M)
    return m.group(1).strip("'\"") if m else ""


def titulo_evento(red, formato, titulo, estado):
    base = f"[{SIGLAS_RED.get(red, red)}] {formato.capitalize()} · {titulo}"
    return {"tentativo": "(tentativo) ", "publicado": "✓ "}.get(estado, "") + base


def armar_calendario(raiz, dias):
    """Eventos que deberían estar en el calendario y eventos a cerrar. Solo lee."""
    ahora = hoy()
    desde, hasta = ahora - timedelta(days=7), ahora + timedelta(days=dias)
    eventos, cerrar = [], []

    def en_ventana(fecha):
        return desde <= datetime.fromisoformat(fecha).date() <= hasta

    def agregar(tipo, d, fecha, estado, titulo, descripcion):
        cid = d.get("calendario_evento_id") or ""
        eventos.append({"tipo": tipo, "id": d["id"], "fecha": fecha, "todo_el_dia": len(fecha) == 10,
                        "estado": estado, "titulo": titulo_evento(d["red"], d.get("formato", "video"), titulo, estado),
                        "descripcion": descripcion, "calendario_evento_id": cid,
                        "accion": "revisar" if cid else "crear"})

    for _, d, _ in todos_espacios(raiz):
        cid = d.get("calendario_evento_id")
        if d["estado"] == "abierto":
            if en_ventana(d["fecha"]) and datetime.fromisoformat(d["fecha"]).date() >= ahora:
                desc = "Espacio planificado, todavía sin material." + (f"\n{d['nota']}" if d.get("nota") else "")
                agregar("espacio", d, d["fecha"], "tentativo", d["titulo"], desc + f"\nespacio: {d['id']}")
        elif cid:
            cerrar.append({"tipo": "espacio", "id": d["id"], "motivo": d["estado"], "calendario_evento_id": cid})

    for _, d, _ in todas_pubs(raiz):
        cid = d.get("calendario_evento_id")
        if d["estado"] in ("archivado", "fallido"):
            if cid:
                cerrar.append({"tipo": "publicacion", "id": d["id"], "motivo": d["estado"], "calendario_evento_id": cid})
            continue
        if d["estado"] in ("programado", "publicado"):
            fecha, estado = d.get("fecha_programada"), "confirmado" if d["estado"] == "programado" else "publicado"
        else:
            fecha, estado = d.get("fecha_sugerida"), "tentativo"
        if not fecha or not en_ventana(fecha):
            continue
        titulo = d.get("titulo") or desc_video(raiz, d["video_id"], 40)
        desc = f"Estado: {d['estado']}"
        if d.get("caption"):
            desc += "\n" + (d["caption"] if len(d["caption"]) <= 200 else d["caption"][:199] + "…")
        if d.get("post_id"):
            desc += f"\n{d['post_id']}"
        agregar("publicacion", d, fecha, estado, titulo, desc + f"\nficha: {d['id']}")

    eventos.sort(key=lambda x: (x["fecha"], x["id"]))
    return {"zona": leer_zona(raiz), "desde": desde.isoformat(), "hasta": hasta.isoformat(),
            "eventos": eventos, "cerrar": cerrar}


def cmd_calendario_listar(raiz, a):
    """Lo que debería estar en el calendario de la marca. No toca el calendario: lo hace la skill."""
    res = armar_calendario(raiz, a.dias)
    eventos, cerrar = res["eventos"], res["cerrar"]
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    if not eventos and not cerrar:
        print("(nada para el calendario)")
        return
    for x in eventos:
        print(f"{x['accion']:<8} {x['fecha']:<16} {x['titulo']}")
    for x in cerrar:
        print(f"cerrar   {x['id'][:8]} ({x['motivo']})")


def ics_texto(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\n").replace("\n", "\\n")


def ics_linea(linea):
    """Pliega la línea a 75 octetos como máximo (RFC 5545), sin partir caracteres."""
    partes, actual, n = [], "", 0
    for c in linea:
        w = len(c.encode("utf-8"))
        if n + w > (75 if not partes else 74):
            partes.append(actual)
            actual, n = "", 0
        actual += c
        n += w
    partes.append(actual)
    return "\r\n ".join(partes)


def ics_fecha(fecha, zona):
    """(DTSTART, DTEND) de un evento, con su parámetro. Con hora: UTC si hay datos de zonas horarias;
    si no, la hora local con TZID; sin zona, hora flotante."""
    if len(fecha) == 10:
        d = date.fromisoformat(fecha)
        return (";VALUE=DATE:" + d.strftime("%Y%m%d"), ";VALUE=DATE:" + (d + timedelta(days=1)).strftime("%Y%m%d"))
    ini = datetime.fromisoformat(fecha)
    fin, f = ini + timedelta(minutes=30), "%Y%m%dT%H%M%S"
    try:
        from zoneinfo import ZoneInfo
        utc, z = ZoneInfo("UTC"), ZoneInfo(zona)
        return (":" + ini.replace(tzinfo=z).astimezone(utc).strftime(f) + "Z",
                ":" + fin.replace(tzinfo=z).astimezone(utc).strftime(f) + "Z")
    except Exception:
        param = f";TZID={zona}" if zona else ""
        return param + ":" + ini.strftime(f), param + ":" + fin.strftime(f)


def cmd_calendario_ics(raiz, a):
    """Escribe un archivo .ics con lo que debería estar en el calendario, para quien no usa Google Calendar."""
    res = armar_calendario(raiz, a.dias)
    sello = hoy().strftime("%Y%m%d") + "T000000Z"
    lineas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//redes-sociales//calendario//ES", "CALSCALE:GREGORIAN"]
    for e in res["eventos"]:
        ini, fin = ics_fecha(e["fecha"], res["zona"])
        lineas += ["BEGIN:VEVENT", f"UID:{e['id']}@redes-sociales", f"DTSTAMP:{sello}",
                   "DTSTART" + ini, "DTEND" + fin,
                   "SUMMARY:" + ics_texto(e["titulo"]), "DESCRIPTION:" + ics_texto(e["descripcion"]),
                   "STATUS:" + {"tentativo": "TENTATIVE"}.get(e["estado"], "CONFIRMED"), "END:VEVENT"]
    lineas.append("END:VCALENDAR")
    destino = a.salida or os.path.join(raiz, "calendario", "calendario.ics")
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
    with open(destino, "w", encoding="utf-8", newline="") as f:
        f.write("".join(ics_linea(x) + "\r\n" for x in lineas))
    print(f"{len(res['eventos'])} evento(s) en {destino}")
    if res["cerrar"]:
        print(f"Ojo: {len(res['cerrar'])} evento(s) ya no corresponden; un .ics no borra, bórralos a mano en tu calendario.")


# ---------- avisos por WhatsApp (opcional) ----------

CANALES_WHATSAPP = {"callmebot", "manual"}
LIMITE_MENSAJE = 1000
CALLMEBOT_URL = "https://api.callmebot.com/whatsapp.php"


def leer_canal_whatsapp(raiz):
    """Canal de `whatsapp: { canal: ... }` (o en bloque, con `canal:` indentado debajo) en
    config/marca.yaml; "" si no está (apagado). Ignora los comentarios."""
    with open(os.path.join(raiz, "config", "marca.yaml"), encoding="utf-8") as f:
        lineas = [re.sub(r"\s#.*$|^#.*$", "", x.rstrip("\n")) for x in f]
    canal, dentro = "", False
    for linea in lineas:
        if re.match(r"^whatsapp:", linea):
            dentro = True
        elif dentro and linea.strip() and not linea[0].isspace():
            break
        if dentro:
            m = re.search(r"\bcanal:\s*['\"]?([\w-]*)", linea)
            if m:
                canal = m.group(1)
                break
    if canal and canal not in CANALES_WHATSAPP:
        raise Error(f"whatsapp.canal debe ser uno de {sorted(CANALES_WHATSAPP)}, recibí: {canal!r}")
    return canal


def partir_mensaje(encabezado, bloques):
    """Agrupa los bloques en mensajes de LIMITE_MENSAJE caracteres como máximo.
    Devuelve [(texto, [índices de bloques])]."""
    mensajes, actual, idx = [], encabezado, []
    cabe = LIMITE_MENSAJE - len(encabezado) - 2
    trozos = [(i, b[j:j + cabe]) for i, b in enumerate(bloques) for j in range(0, max(len(b), 1), cabe)]
    for i, b in trozos:
        if idx and len(actual) + 2 + len(b) > LIMITE_MENSAJE:
            mensajes.append((actual, idx))
            actual, idx = encabezado, []
        actual += "\n\n" + b
        if i not in idx:
            idx.append(i)
    if idx:
        mensajes.append((actual, idx))
    return mensajes


def credenciales(*nombres):
    valores = [os.environ.get(n, "").strip() for n in nombres]
    faltan = [n for n, v in zip(nombres, valores) if not v]
    if faltan:
        raise Error("Faltan variables de entorno: " + ", ".join(faltan) +
                    " (ver references/whatsapp.md de programar-y-sincronizar).")
    return valores


def enviar_callmebot(texto):
    tel, clave = credenciales("REDES_WHATSAPP_TELEFONO", "REDES_CALLMEBOT_APIKEY")
    url = CALLMEBOT_URL + "?" + urllib.parse.urlencode({"phone": tel, "text": texto, "apikey": clave})
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            cuerpo = r.read().decode("utf-8", "replace")
    except Exception as e:
        raise Error(f"CallMeBot no respondió ({type(e).__name__}). No se marcó nada como avisado.")
    if "queued" not in cuerpo.lower() and "sent" not in cuerpo.lower():
        resumen = re.sub(r"<[^>]+>", " ", cuerpo)
        for secreto in {clave, urllib.parse.quote(clave), urllib.parse.quote_plus(clave), tel, urllib.parse.quote(tel)}:
            resumen = resumen.replace(secreto, "***")
        raise Error("CallMeBot rechazó el mensaje: " + " ".join(resumen.split())[:200])


def enlace_wa_me(texto):
    tel = re.sub(r"\D", "", os.environ.get("REDES_WHATSAPP_TELEFONO", ""))
    return f"https://wa.me/{tel}?text={urllib.parse.quote(texto)}"


def entregar(raiz, mensajes, al_entregar):
    """Envía cada mensaje por el canal activo y llama al_entregar(índices) tras cada envío correcto."""
    canal = leer_canal_whatsapp(raiz)
    if not canal:
        raise Error("WhatsApp está desactivado. Para activarlo agrega `whatsapp: { canal: callmebot }` "
                    "(o `manual`) a config/marca.yaml.")
    for texto, idx in mensajes:
        if canal == "callmebot":
            enviar_callmebot(texto)
        else:
            print(enlace_wa_me(texto))
        al_entregar(idx)
    return canal


def cmd_aviso_publicadas(raiz, a):
    """Resume lo publicado que aún no se avisó; con --enviar lo manda por WhatsApp y lo marca."""
    pendientes = [(r, d, c) for r, d, c in todas_pubs(raiz) if d["estado"] == "publicado" and not d.get("avisado_en")]
    if not pendientes:
        print("(nada nuevo publicado para avisar)")
        return
    bloques = []
    for _, d, _ in pendientes:
        titulo = d.get("titulo") or desc_video(raiz, d["video_id"], 40)
        enlace = d.get("post_id") or "sin enlace"
        bloques.append(f"[{SIGLAS_RED.get(d['red'], d['red'])}] {titulo} ({d.get('publicado_en', '')})\n{enlace}")
    mensajes = partir_mensaje(f"Publicado ({len(pendientes)}):", bloques)
    if not a.enviar:
        print("\n\n---\n\n".join(t for t, _ in mensajes))
        return

    def marcar(idx):
        for i in idx:
            ruta, d, cuerpo = pendientes[i]
            d["avisado_en"] = hoy().isoformat()
            anotar(d, "avisada por WhatsApp")
            escribir_ficha(ruta, d, cuerpo)

    canal = entregar(raiz, mensajes, marcar)
    print(f"{len(pendientes)} publicación(es) avisada(s) por WhatsApp ({canal}).")


def cmd_aviso_ideas(raiz, a):
    """Manda por WhatsApp las ideas indicadas (sin --enviar, solo muestra el mensaje)."""
    ideas = []
    for ref in a.ideas:
        iid = resolver(dir_ideas(raiz), ref, "idea", "ideas")
        ideas.append(leer_ficha(os.path.join(dir_ideas(raiz), iid + ".md")))
    bloques = []
    for d, cuerpo in ideas:
        tipo = IDEA_TIPOS.get(d.get("tipo"), (None, d.get("formato", "").capitalize()))[1]
        partes = [f"*{d['titulo']}*", "Tipo: " + tipo + (f" · {d['duracion']}" if d.get("duracion") else "")]
        for campo, etiqueta in [("descripcion", "De qué trata"), ("gancho", "Gancho"), ("desarrollo", "Desarrollo"),
                                ("remate", "Remate"), ("que_grabar", "Qué grabar"), ("texto_borrador", "Texto"),
                                ("resumen", "Notas")]:
            if d.get(campo):
                partes.append(f"{etiqueta}: {d[campo]}")
        if cuerpo.strip():
            partes.append(cuerpo.strip())
        bloques.append("\n".join(partes))
    mensajes = partir_mensaje(f"Ideas ({len(ideas)}):", bloques)
    if not a.enviar:
        print("\n\n---\n\n".join(t for t, _ in mensajes))
        return
    canal = entregar(raiz, mensajes, lambda idx: None)
    print(f"{len(ideas)} idea(s) enviada(s) por WhatsApp ({canal}).")


# ---------- consultas (el KPI de la marca) ----------

def ruta_consultas(raiz):
    return os.path.join(raiz, "seguimiento", "consultas.csv")


def leer_consultas(raiz):
    ruta = ruta_consultas(raiz)
    if not os.path.isfile(ruta):
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def cmd_consulta_registrar(raiz, a):
    fecha = validar_fecha(a.fecha, "fecha") if a.fecha else hoy().isoformat()
    pub = ""
    if a.publicacion:
        pub = cargar_pub(raiz, a.publicacion)[1]["id"]
    filas = leer_consultas(raiz)
    filas.append({"fecha": fecha[:10], "canal": a.canal, "tipo": a.tipo or "", "de_donde_vino": a.origen or "", "publicacion": pub, "nota": a.nota or ""})
    import io as _io
    buf = _io.StringIO()
    w = csv.DictWriter(buf, fieldnames=CSV_CAB, lineterminator="\n")
    w.writeheader()
    w.writerows(filas)
    escribir_atomico(ruta_consultas(raiz), buf.getvalue())
    print(f"consulta registrada ({len(filas)} en total)")


def cmd_consulta_resumen(raiz, a):
    desde = hoy() - timedelta(days=7 * a.semanas)
    filas = [f for f in leer_consultas(raiz) if date.fromisoformat(f["fecha"]) > desde]
    if not filas:
        print(f"Sin consultas en las últimas {a.semanas} semanas.")
        return
    por_semana, por_canal, por_origen, por_tipo = {}, {}, {}, {}
    for f in filas:
        d = date.fromisoformat(f["fecha"])
        lunes = (d - timedelta(days=d.weekday())).isoformat()
        por_semana[lunes] = por_semana.get(lunes, 0) + 1
        por_canal[f["canal"]] = por_canal.get(f["canal"], 0) + 1
        t = f.get("tipo") or "sin tipo"
        por_tipo[t] = por_tipo.get(t, 0) + 1
        o = f.get("de_donde_vino") or "sin dato"
        por_origen[o] = por_origen.get(o, 0) + 1
    print(f"{len(filas)} consultas en las últimas {a.semanas} semanas")
    print("Por semana (lunes):", ", ".join(f"{k}: {v}" for k, v in sorted(por_semana.items())))
    print("Por canal:", ", ".join(f"{k}: {v}" for k, v in sorted(por_canal.items(), key=lambda x: -x[1])))
    print("Por tipo:", ", ".join(f"{k}: {v}" for k, v in sorted(por_tipo.items(), key=lambda x: -x[1])))
    print("De dónde vinieron:", ", ".join(f"{k}: {v}" for k, v in sorted(por_origen.items(), key=lambda x: -x[1])))


# ---------- métricas y puntaje ----------

def numero(txt):
    try:
        v = float(txt)
        return int(v) if v == int(v) else v
    except ValueError:
        return txt


def cmd_pub_metricas(raiz, a):
    ruta, datos, cuerpo = cargar_pub(raiz, a.pub)
    if datos["estado"] not in ("publicado", "archivado"):
        raise Error(f"Solo se miden publicaciones ya publicadas (esta está en {datos['estado']}).")
    m = datos.get("metricas") or {}
    for par in a.set:
        if "=" not in par:
            raise Error(f"--set espera CLAVE=VALOR, recibí {par!r}")
        k, v = par.split("=", 1)
        m[k.strip()] = numero(v.strip())
    m["medido_en"] = hoy().isoformat()
    datos["metricas"] = m
    anotar(datos, "métricas actualizadas")
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} métricas: {json.dumps(m, ensure_ascii=False)}")


def numeros(txt, nombre):
    try:
        return [float(x) for x in txt.split(",") if x.strip()]
    except ValueError:
        raise Error(f"{nombre} debe ser una lista de números separados por comas")


def cmd_puntaje(raiz, a):
    """Puntaje atípico = vistas del post ÷ mediana de los últimos posts de esa cuenta."""
    hist = numeros(a.historial, "--historial")
    if len(hist) < 3:
        raise Error("Hacen falta al menos 3 posts de historial (lo ideal son 10 a 12).")
    mediana = statistics.median(hist)
    if mediana <= 0:
        raise Error("La mediana del historial es 0: no se puede calcular.")
    p = a.vistas / mediana
    veredicto = "estudiar" if p >= a.umbral_estudiar else "mirar" if p >= a.umbral_mirar else "ignorar"
    out = {"vistas": a.vistas, "mediana_historial": mediana, "n_historial": len(hist),
           "puntaje": round(p, 2), "veredicto": veredicto, "avisos": []}
    if len(hist) < 8:
        out["avisos"].append(f"Historial corto ({len(hist)} posts): tómalo con cautela.")
    if a.interacciones is not None:
        if not a.historial_interacciones:
            raise Error("Con --interacciones indica también --historial-interacciones.")
        hi = numeros(a.historial_interacciones, "--historial-interacciones")
        if len(hi) != len(hist):
            raise Error("--historial-interacciones debe tener los mismos posts que --historial.")
        ratios = [i / v for i, v in zip(hi, hist) if v > 0]
        mr = statistics.median(ratios)
        r = a.interacciones / a.vistas if a.vistas else 0
        out["interaccion_post"] = round(r, 4)
        out["interaccion_mediana"] = round(mr, 4)
        if mr > 0 and r < 0.5 * mr:
            out["avisos"].append("Muchas vistas con poca interacción frente a lo normal de esa cuenta: puede ser impulso pagado o una audiencia que no engancha. Desconfía.")
            if veredicto in ("mirar", "estudiar"):
                out["veredicto_por_vistas"] = veredicto
                out["veredicto"] = "dudoso"
    print(json.dumps(out, ensure_ascii=False, indent=2))


# ---------- poda ----------

def edad_dias(txt):
    return (hoy() - date.fromisoformat(txt[:10])).days


def cmd_poda_listar(raiz, a):
    lim_ideas = leer_plazo(raiz, "poda_ideas_dias", 30)
    lim_pubs = leer_plazo(raiz, "archivo_publicaciones_dias", 90)
    lim_inter = leer_plazo(raiz, "purga_interacciones_dias", 30)
    res = {"ideas": [], "publicaciones": [], "estancadas": [], "interacciones": []}
    for _, d, _ in todas_ideas(raiz):
        if d["estado"] in ("nueva", "elegida", "descartada") and edad_dias(d["creada"]) >= lim_ideas:
            res["ideas"].append({"id": d["id"], "titulo": d["titulo"], "estado": d["estado"], "dias": edad_dias(d["creada"])})
    for _, d, _ in todas_pubs(raiz):
        if d["estado"] == "publicado" and d.get("publicado_en") and edad_dias(d["publicado_en"]) >= lim_pubs:
            res["publicaciones"].append({"id": d["id"], "red": d["red"], "dias": edad_dias(d["publicado_en"])})
    for _, d, _ in todas_pubs(raiz):
        if d["estado"] in ("entrada", "propuesto", "aprobado") and d.get("historial"):
            try:
                dias = edad_dias(d["historial"][-1][:10])
            except ValueError:
                continue
            if dias >= lim_ideas:
                res["estancadas"].append({"id": d["id"], "red": d["red"], "estado": d["estado"], "dias": dias})
    carpeta = os.path.join(raiz, "interacciones")
    if os.path.isdir(carpeta):
        ahora = datetime.combine(hoy(), datetime.min.time()).timestamp()
        for dirpath, _, files in os.walk(carpeta):
            for n in files:
                ruta = os.path.join(dirpath, n)
                dias = int((ahora - os.path.getmtime(ruta)) // 86400)
                if dias >= lim_inter:
                    res["interacciones"].append({"archivo": os.path.relpath(ruta, raiz), "dias": dias})
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    print(f"Ideas sin usar (>= {lim_ideas} días): {len(res['ideas'])}")
    for x in res["ideas"]:
        print(f"  {x['id'][:8]}  {x['estado']:<10} {x['dias']} días  {x['titulo']}")
    print(f"Publicaciones para archivar (>= {lim_pubs} días): {len(res['publicaciones'])}")
    for x in res["publicaciones"]:
        print(f"  {x['id'][:8]}-{x['red']}  {x['dias']} días")
    print(f"Publicaciones estancadas sin cambios (>= {lim_ideas} días): {len(res['estancadas'])}")
    for x in res["estancadas"]:
        print(f"  {x['id'][:8]}-{x['red']}  {x['estado']:<9} {x['dias']} días")
    print(f"Interacciones para revisar (>= {lim_inter} días, solo locales): {len(res['interacciones'])}")
    for x in res["interacciones"]:
        print(f"  {x['archivo']}  {x['dias']} días")



# ---------- identidad visual ----------

PLATAFORMAS_VISUALES = ["canva", "higgsfield", "otra"]
HEX = re.compile(r"#[0-9a-fA-F]{6}")


def cargar_visual(raiz):
    """Lee config/visual.json: la identidad visual de la marca, fuente de verdad para
    cualquier herramienta (manual, Canva, Higgsfield u otra).
    Formato: {"colores":[{nombre,hex,rol}], "fuentes":[{nombre,uso}], "logos":[{clave,archivo,uso}],
              "estilo":{"descripcion","evitar":[]}, "plataformas":{"canva":{...},"higgsfield":{...}}}"""
    ruta = os.path.join(raiz, "config", "visual.json")
    if not os.path.isfile(ruta):
        raise Error("No existe config/visual.json: falta capturar la identidad visual (skill identidad-visual).")
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except ValueError as e:
        raise Error(f"config/visual.json no es un JSON válido: {e}")


def revisar_visual(raiz, v):
    problemas, avisos = [], []
    colores = v.get("colores") or []
    if not colores:
        problemas.append("no hay colores definidos")
    vistos = set()
    for c in colores:
        if not HEX.fullmatch(str(c.get("hex", ""))):
            problemas.append(f"color {c.get('nombre', '?')!r}: hex inválido {c.get('hex')!r} (usa #RRGGBB)")
        if not c.get("rol"):
            avisos.append(f"color {c.get('nombre', '?')!r} sin rol (principal, secundario, acento, fondo, texto)")
        if c.get("hex", "").lower() in vistos:
            avisos.append(f"color repetido {c.get('hex')}")
        vistos.add(c.get("hex", "").lower())
    logos = v.get("logos") or []
    if not logos:
        problemas.append("no hay logos definidos")
    for lg in logos:
        if not lg.get("clave") or not lg.get("archivo"):
            problemas.append("un logo necesita clave y archivo")
            continue
        if not os.path.isfile(os.path.join(raiz, lg["archivo"])):
            problemas.append(f"logo {lg['clave']!r}: no existe el archivo {lg['archivo']}")
        if not lg.get("uso"):
            avisos.append(f"logo {lg['clave']!r} sin indicar cuándo usarlo (fondo claro u oscuro, tamaño mínimo)")
    if not v.get("fuentes"):
        avisos.append("no hay tipografías definidas")
    if not (v.get("estilo") or {}).get("descripcion"):
        avisos.append("falta la descripción del estilo de imagen")
    plat = v.get("plataformas") or {}
    for nombre in plat:
        if nombre not in PLATAFORMAS_VISUALES:
            problemas.append(f"plataforma desconocida {nombre!r} (válidas: {PLATAFORMAS_VISUALES})")
    return problemas, avisos


def estado_plataformas(v):
    """Qué falta aprovisionar en cada herramienta que la marca usa."""
    pend = []
    plat = v.get("plataformas") or {}
    logos = [lg["clave"] for lg in v.get("logos") or []]
    if "canva" in plat:
        c = plat["canva"]
        if not c.get("brand_kit_id"):
            pend.append("canva: falta brand_kit_id (el kit de marca se crea a mano en Canva y se registra aquí)")
        falt = [k for k in logos if k not in (c.get("logos") or {})]
        if falt:
            pend.append(f"canva: logos sin subir a la biblioteca: {', '.join(falt)}")
    if "higgsfield" in plat:
        h = plat["higgsfield"]
        el = h.get("elementos") or {}
        falt = [k for k in logos if k not in el]
        if falt:
            pend.append(f"higgsfield: logos sin guardar como elemento: {', '.join(falt)}")
        if not h.get("estilo_prompt"):
            pend.append("higgsfield: falta estilo_prompt (frase de estilo que se antepone a cada encargo)")
    return pend


def cmd_visual_validar(raiz, a):
    v = cargar_visual(raiz)
    problemas, avisos = revisar_visual(raiz, v)
    pend = estado_plataformas(v)
    for x in avisos:
        print(" ~", x)
    for x in pend:
        print(" · pendiente en", x)
    if problemas:
        print(f"{len(problemas)} problema(s):")
        for x in problemas:
            print(" -", x)
        sys.exit(1)
    if not avisos and not pend:
        print("Identidad visual en orden.")


def cmd_visual_id(raiz, a):
    """Guarda un id de plataforma: visual-id canva brand_kit_id XXXX | visual-id canva logos.principal MAxxx"""
    ruta = os.path.join(raiz, "config", "visual.json")
    v = cargar_visual(raiz)
    if a.plataforma not in PLATAFORMAS_VISUALES:
        raise Error(f"plataforma debe ser una de {PLATAFORMAS_VISUALES}")
    partes = a.ruta.split(".")
    if not all(re.fullmatch(r"[a-z0-9_]+", x) for x in partes) or len(partes) > 2:
        raise Error("ruta inválida (usa clave o grupo.clave, en minúsculas)")
    nodo = v.setdefault("plataformas", {}).setdefault(a.plataforma, {})
    for x in partes[:-1]:
        nodo = nodo.setdefault(x, {})
    nodo[partes[-1]] = a.valor
    escribir_atomico(ruta, json.dumps(v, ensure_ascii=False, indent=2) + "\n")
    print(f"{a.plataforma}.{a.ruta} guardado")


def cmd_visual_resumen(raiz, a):
    """Bloque de marca listo para pegar en un encargo (a mano, Canva, Higgsfield...)."""
    v = cargar_visual(raiz)
    problemas, _ = revisar_visual(raiz, v)
    if problemas:
        raise Error("La identidad visual tiene problemas; corre visual-validar. Primero: " + problemas[0])
    lineas = ["IDENTIDAD VISUAL (obligatoria en toda pieza)"]
    lineas.append("Colores: " + "; ".join(f"{c['nombre']} {c['hex']} ({c.get('rol', '')})" for c in v["colores"]))
    if v.get("fuentes"):
        lineas.append("Tipografías: " + "; ".join(f"{f['nombre']} ({f.get('uso', '')})" for f in v["fuentes"]))
    lineas.append("Logos: " + "; ".join(f"{lg['clave']} = {lg['archivo']} ({lg.get('uso', '')})" for lg in v["logos"]))
    est = v.get("estilo") or {}
    if est.get("descripcion"):
        lineas.append("Estilo: " + est["descripcion"])
    if est.get("evitar"):
        lineas.append("Evitar: " + "; ".join(est["evitar"]))
    if a.plataforma:
        if a.plataforma not in PLATAFORMAS_VISUALES:
            raise Error(f"plataforma debe ser una de {PLATAFORMAS_VISUALES}")
        datos = (v.get("plataformas") or {}).get(a.plataforma)
        if not datos:
            raise Error(f"La marca no tiene {a.plataforma} en config/visual.json.")
        pend = [x for x in estado_plataformas(v) if x.startswith(a.plataforma + ":")]
        if pend:
            raise Error("La marca aún no está aprovisionada en " + a.plataforma + ": " + "; ".join(pend))
        lineas.append(f"Ids en {a.plataforma}: " + json.dumps(datos, ensure_ascii=False))
    print("\n".join(lineas))


# ---------- panel ----------

def cmd_panel(raiz, a):
    """Abre el tablero local (panel.py). Solo desde una terminal interactiva de la persona."""
    # Entrada y salida: en Windows NUL dice ser terminal, y el token se muestra por la salida.
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise Error("El panel lo abre la persona dueña de la marca, no Claude: pídele que haga doble clic en "
                    "«Abrir panel» en la carpeta de la marca o que corra `python tools/redes.py panel` en su terminal.")
    import panel  # mismo directorio que este script
    panel.servir(raiz, a.puerto, abrir=not a.no_abrir)


# ---------- CLI ----------

def construir_parser():
    p = argparse.ArgumentParser(prog="redes.py", description="Fichas de videos y publicaciones.")
    p.add_argument("--version", action="version", version=f"redes.py {VERSION}")
    p.add_argument("--raiz", help="Carpeta raíz de la marca (por defecto se busca config/marca.yaml hacia arriba)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("video-nuevo", help="Crea la ficha de un video")
    s.add_argument("--descripcion", required=True)
    s.add_argument("--idea-central")
    s.add_argument("--origen")
    s.add_argument("--drive-url")
    s.add_argument("--ruta-local")
    s.add_argument("--evento")
    s.add_argument("--attr", action="append", metavar="CLAVE=VALOR",
                   help="atributo definido por la marca en config/atributos.json (repetible)")
    s.set_defaults(fn=cmd_video_nuevo)

    s = sub.add_parser("video-aptitud", help="Firma (o quita) la aptitud de un video")
    s.add_argument("video")
    s.add_argument("--firmar", action="store_true")
    s.add_argument("--por", help="quién confirma la aptitud (obligatorio al firmar)")
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_video_aptitud)

    s = sub.add_parser("video-editar", help="Corrige descripción, idea central, origen, ruta, Drive o evento de un video "
                                            "(no reabre la aptitud)")
    s.add_argument("video")
    for c in CAMPOS_VIDEO:
        s.add_argument("--" + c.replace("_", "-"), dest=c)
    s.add_argument("--evento", help='id del evento; "" lo quita')
    s.set_defaults(fn=cmd_video_editar)

    s = sub.add_parser("video-atributo", help="Cambia atributos de un video (reabre la aptitud si estaba firmada)")
    s.add_argument("video")
    s.add_argument("--attr", action="append", metavar="CLAVE=VALOR", required=True)
    s.set_defaults(fn=cmd_video_atributo)

    s = sub.add_parser("pub-nueva", help="Crea la publicación de un video en una red")
    s.add_argument("video")
    s.add_argument("--red", required=True)
    s.add_argument("--formato", choices=FORMATOS_PUB, default="video")
    s.add_argument("--titulo", help="obligatorio en YouTube")
    s.add_argument("--texto-en-pantalla", help="texto que se escribe sobre una historia o imagen")
    s.add_argument("--caption")
    s.add_argument("--hashtags", help="separados por coma")
    s.add_argument("--fecha-sugerida")
    s.add_argument("--programador", choices=sorted(PROGRAMADORES))
    s.set_defaults(fn=cmd_pub_nueva)

    s = sub.add_parser("pub-editar", help="Edita campos de una publicación (no el estado)")
    s.add_argument("pub")
    for c in sorted(CAMPOS_EDITABLES):
        s.add_argument("--" + ("texto-en-pantalla" if c == "texto_pantalla" else c.replace("_", "-")), dest=c)
    s.set_defaults(fn=cmd_pub_editar)

    s = sub.add_parser("pub-estado", help="Cambia el estado aplicando las reglas")
    s.add_argument("pub")
    s.add_argument("estado", choices=ESTADOS)
    s.add_argument("--motivo")
    s.add_argument("--fecha", help="solo con publicado: fecha real en que salió (AAAA-MM-DD[THH:MM]); por defecto hoy")
    s.set_defaults(fn=cmd_pub_estado)

    s = sub.add_parser("listar", help="Lista publicaciones")
    s.add_argument("--estado", choices=ESTADOS)
    s.add_argument("--red")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_listar)

    s = sub.add_parser("vencer", help="Devuelve a propuesto los aprobados que superaron el plazo")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_vencer)

    s = sub.add_parser("atributos", help="Muestra los atributos de video que define la marca")
    s.set_defaults(fn=cmd_atributos)

    s = sub.add_parser("video-listar", help="Lista los videos y sus publicaciones")
    s.add_argument("--sin-publicar", action="store_true", help="solo videos sin publicaciones")
    s.set_defaults(fn=cmd_video_listar)


    s = sub.add_parser("idea-nueva", help="Guarda una idea (respeta el tope de ideas vivas)")
    s.add_argument("--titulo", required=True)
    s.add_argument("--origen", choices=IDEA_ORIGENES, required=True)

    def campos_idea(s):
        s.add_argument("--formato", choices=IDEA_FORMATOS, help="formato general; si falta, sale de --tipo")
        s.add_argument("--tipo", choices=sorted(IDEA_TIPOS), help="pieza concreta: reel, historia, video_largo...")
        s.add_argument("--duracion", help='ej. "15 s" o "8 imágenes"')
        s.add_argument("--descripcion", help="de qué trata el contenido")
        s.add_argument("--gancho")
        s.add_argument("--desarrollo")
        s.add_argument("--remate")
        s.add_argument("--que-grabar")
        s.add_argument("--texto", help="borrador del texto de la publicación")
        s.add_argument("--pilar")
        s.add_argument("--referencia-url")
        s.add_argument("--resumen")
    campos_idea(s)
    s.set_defaults(fn=cmd_idea_nueva)

    s = sub.add_parser("idea-editar", help="Completa o corrige los campos de una idea")
    s.add_argument("idea")
    s.add_argument("--titulo")
    campos_idea(s)
    s.set_defaults(fn=cmd_idea_editar)

    s = sub.add_parser("idea-listar", help="Lista ideas (por defecto solo las vivas)")
    s.add_argument("--estado", choices=IDEA_ESTADOS)
    s.add_argument("--todas", action="store_true")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_idea_listar)

    s = sub.add_parser("idea-estado", help="Cambia el estado de una idea")
    s.add_argument("idea")
    s.add_argument("estado", choices=IDEA_ESTADOS)
    s.add_argument("--video", help="obligatorio al marcar convertida")
    s.set_defaults(fn=cmd_idea_estado)

    s = sub.add_parser("evento-nuevo", help="Registra un evento o fecha importante")
    s.add_argument("--titulo", required=True)
    s.add_argument("--fecha", required=True, help="AAAA-MM-DD o AAAA-MM-DDTHH:MM")
    s.add_argument("--tipo")
    s.add_argument("--lugar")
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_evento_nuevo)

    s = sub.add_parser("evento-listar", help="Lista los próximos eventos")
    s.add_argument("--dias", type=int, help="solo los de los próximos N días")
    s.add_argument("--todos", action="store_true", help="incluye pasados y cancelados")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_evento_listar)

    s = sub.add_parser("evento-estado", help="Activa o cancela un evento")
    s.add_argument("evento")
    s.add_argument("estado", choices=["activo", "cancelado"])
    s.set_defaults(fn=cmd_evento_estado)

    s = sub.add_parser("espacio-nuevo", help="Reserva un espacio planificado que aún no tiene publicación")
    s.add_argument("--fecha", required=True, help="AAAA-MM-DD o AAAA-MM-DDTHH:MM")
    s.add_argument("--red", required=True)
    s.add_argument("--formato", choices=FORMATOS_PUB, default="video")
    s.add_argument("--titulo", required=True, help="título tentativo")
    s.add_argument("--idea", help="idea de la que sale")
    s.add_argument("--evento", help="evento al que acompaña")
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_espacio_nuevo)

    s = sub.add_parser("espacio-listar", help="Lista espacios (por defecto solo los abiertos)")
    s.add_argument("--estado", choices=ESPACIO_ESTADOS)
    s.add_argument("--dias", type=int, help="solo los de los próximos N días")
    s.add_argument("--todos", action="store_true", help="incluye cubiertos y cancelados")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_espacio_listar)

    s = sub.add_parser("espacio-editar", help="Edita fecha, red, formato, título, nota o evento del calendario")
    s.add_argument("espacio")
    for c in sorted(CAMPOS_ESPACIO):
        s.add_argument("--" + c.replace("_", "-"), dest=c)
    s.set_defaults(fn=cmd_espacio_editar)

    s = sub.add_parser("espacio-estado", help="Abre, reabre (descubre) o cancela un espacio")
    s.add_argument("espacio")
    s.add_argument("estado", choices=["abierto", "cancelado"])
    s.add_argument("--motivo")
    s.set_defaults(fn=cmd_espacio_estado)

    s = sub.add_parser("espacio-cubrir", help="Asocia una publicación a un espacio y le pasa su evento del calendario")
    s.add_argument("espacio")
    s.add_argument("pub")
    s.set_defaults(fn=cmd_espacio_cubrir)

    s = sub.add_parser("calendario-listar", help="Qué debería estar en el calendario de la marca y qué hay que cerrar")
    s.add_argument("--dias", type=int, default=30, help="hasta cuántos días adelante (por defecto 30)")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_calendario_listar)

    s = sub.add_parser("calendario-ics", help="Escribe un .ics con lo que debería estar en el calendario (modo manual)")
    s.add_argument("--dias", type=int, default=30, help="hasta cuántos días adelante (por defecto 30)")
    s.add_argument("--salida", help="ruta del archivo (por defecto calendario/calendario.ics en la marca)")
    s.set_defaults(fn=cmd_calendario_ics)

    s = sub.add_parser("aviso-publicadas", help="Resumen de lo publicado sin avisar; con --enviar lo manda por WhatsApp (opcional)")
    s.add_argument("--enviar", action="store_true", help="Envía y marca como avisadas (requiere whatsapp en marca.yaml)")
    s.set_defaults(fn=cmd_aviso_publicadas)

    s = sub.add_parser("aviso-ideas", help="Mensaje con las ideas indicadas; con --enviar lo manda por WhatsApp (opcional)")
    s.add_argument("ideas", nargs="+")
    s.add_argument("--enviar", action="store_true", help="Envía (requiere whatsapp en marca.yaml)")
    s.set_defaults(fn=cmd_aviso_ideas)

    s = sub.add_parser("consulta-registrar", help="Anota una consulta recibida (el KPI)")
    s.add_argument("--canal", required=True, help="whatsapp, llamada, instagram…")
    s.add_argument("--tipo", help="lo que quiso (pedido, reserva, pregunta de precio, cómo llegar…); lo define la marca")
    s.add_argument("--origen", help="de dónde dice que vino (un video, un amigo, Google…)")
    s.add_argument("--publicacion", help="id de la publicación, si se sabe")
    s.add_argument("--fecha")
    s.add_argument("--nota")
    s.set_defaults(fn=cmd_consulta_registrar)

    s = sub.add_parser("consulta-resumen", help="Resume las consultas de las últimas semanas")
    s.add_argument("--semanas", type=int, default=4)
    s.set_defaults(fn=cmd_consulta_resumen)

    s = sub.add_parser("pub-metricas", help="Guarda métricas de una publicación ya publicada")
    s.add_argument("pub")
    s.add_argument("--set", action="append", required=True, metavar="CLAVE=VALOR")
    s.set_defaults(fn=cmd_pub_metricas)

    s = sub.add_parser("puntaje", help="Puntaje atípico de un post frente al historial de su cuenta (no usa la marca)")
    s.add_argument("--vistas", type=float, required=True)
    s.add_argument("--historial", required=True, help="vistas de los últimos 10 a 12 posts, separadas por comas")
    s.add_argument("--interacciones", type=float)
    s.add_argument("--historial-interacciones", help="interacciones de esos mismos posts")
    s.add_argument("--umbral-mirar", type=float, default=3.0)
    s.add_argument("--umbral-estudiar", type=float, default=5.0)
    s.set_defaults(fn=cmd_puntaje, sin_raiz=True)

    s = sub.add_parser("poda-listar", help="Candidatos a podar o archivar según los plazos")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_poda_listar)


    s = sub.add_parser("visual-validar", help="Revisa config/visual.json y qué falta aprovisionar en cada herramienta")
    s.set_defaults(fn=cmd_visual_validar)

    s = sub.add_parser("visual-id", help="Guarda un id de plataforma (kit de Canva, elemento de Higgsfield...)")
    s.add_argument("plataforma", choices=PLATAFORMAS_VISUALES)
    s.add_argument("ruta", help="clave o grupo.clave, p. ej. brand_kit_id o logos.principal")
    s.add_argument("valor")
    s.set_defaults(fn=cmd_visual_id)

    s = sub.add_parser("visual-resumen", help="Bloque de marca para pegar en un encargo; con --plataforma exige que esté aprovisionada")
    s.add_argument("--plataforma", choices=PLATAFORMAS_VISUALES)
    s.set_defaults(fn=cmd_visual_resumen)

    s = sub.add_parser("panel", help="Abre el tablero de la planificación en el navegador (solo desde tu terminal)")
    s.add_argument("--puerto", type=int, default=8740, help="puerto local (por defecto 8740)")
    s.add_argument("--no-abrir", action="store_true", help="no abre el navegador; solo muestra el enlace")
    s.set_defaults(fn=cmd_panel)

    s = sub.add_parser("validar", help="Revisa todas las fichas")
    s.set_defaults(fn=cmd_validar)
    return p


def main(argv=None):
    a = construir_parser().parse_args(argv)
    try:
        a.fn(None if getattr(a, "sin_raiz", False) else encontrar_raiz(a.raiz), a)
    except Error as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
