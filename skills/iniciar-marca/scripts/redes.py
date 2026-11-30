#!/usr/bin/env python3
"""redes.py: única herramienta que escribe las fichas de una marca.

Solo biblioteca estándar. Las skills llaman a este CLI; nadie más edita
`videos/` ni `publicaciones/`.

Variable de entorno REDES_HOY (AAAA-MM-DD): fija la fecha de hoy, solo para pruebas y simulaciones.

Formato de ficha: cabecera entre líneas `---` con `clave: valor` (valores
en JSON, que es YAML válido) y cuerpo libre en markdown debajo.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import uuid
from datetime import date, datetime, timedelta

VERSION = "0.2.0"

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


def plazo_vencimiento(raiz):
    ruta = os.path.join(raiz, "config", "plazos.yaml")
    if os.path.isfile(ruta):
        with open(ruta, encoding="utf-8") as f:
            m = re.search(r"^\s*vencimiento_aprobado_dias:\s*(\d+)", f.read(), re.M)
            if m:
                return int(m.group(1))
    return VENCIMIENTO_DEFECTO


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


# ---------- comandos ----------

def cmd_video_nuevo(raiz, a):
    atributos = resolver_atributos(raiz, a.attr)
    vid = str(uuid.uuid4())
    datos = {
        "id": vid, "descripcion": a.descripcion, "idea_central": a.idea_central or "",
        "origen": a.origen or "", "drive_url": a.drive_url or "",
        "ruta_local": a.ruta_local or "", "evento_id": a.evento or "",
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
        datos["aptitud"], datos["aptitud_fecha"], datos["aptitud_por"] = "firmada", hoy().isoformat(), a.por
    else:
        datos["aptitud"], datos["aptitud_fecha"], datos["aptitud_por"] = "pendiente", "", ""
    if a.nota:
        cuerpo = (cuerpo + f"\nAptitud {hoy().isoformat()}: {a.nota}\n").lstrip("\n")
    escribir_ficha(ruta, datos, cuerpo)
    print(f"{datos['id']} aptitud={datos['aptitud']}")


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
        "id": pid, "video_id": video["id"], "red": red, "estado": "entrada",
        "titulo": a.titulo or "", "caption": a.caption or "", "hashtags": lista(a.hashtags),
        "fecha_sugerida": validar_fecha(a.fecha_sugerida, "fecha_sugerida") if a.fecha_sugerida else "",
        "fecha_programada": "", "programador": a.programador or "", "programador_id": "",
        "post_id": "", "aprobado_en": "", "publicado_en": "", "metricas": {},
        "historial": [],
    }
    anotar(datos, "creada en entrada")
    escribir_ficha(ruta, datos)
    print(pid)


CAMPOS_EDITABLES = {"titulo", "caption", "hashtags", "fecha_sugerida", "fecha_programada",
                    "programador", "programador_id", "post_id"}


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
    if destino == "propuesto" and not datos.get("caption"):
        raise Error("Para proponer hace falta un caption.")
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


def cambiar_estado(raiz, ruta, datos, cuerpo, destino, motivo="", verificar=True):
    actual = datos["estado"]
    if destino not in ESTADOS:
        raise Error(f"Estado desconocido: {destino}")
    if destino not in TRANSICIONES[actual]:
        permitidos = ", ".join(sorted(TRANSICIONES[actual])) or "ninguno"
        raise Error(f"No se puede pasar de {actual} a {destino}. Desde {actual}: {permitidos}.")
    if verificar:
        comprobar_entrada(raiz, datos, destino, motivo)
    datos["estado"] = destino
    if destino == "aprobado":
        datos["aprobado_en"] = hoy().isoformat()
    elif destino in ("propuesto", "entrada"):
        datos["aprobado_en"] = ""
    elif destino == "publicado":
        datos["publicado_en"] = hoy().isoformat()
    anotar(datos, f"{actual} -> {destino}" + (f" ({motivo})" if motivo else ""))
    escribir_ficha(ruta, datos, cuerpo)


def cmd_pub_estado(raiz, a):
    ruta, datos, cuerpo = cargar_pub(raiz, a.pub)
    cambiar_estado(raiz, ruta, datos, cuerpo, a.estado, a.motivo or "")
    print(f"{datos['id']} -> {a.estado}")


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
        print(f"{id_corto(d):<19} {d['estado']:<10} {f:<16} {d.get('programador') or '-':<7} {desc_video(raiz, d['video_id'])}")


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
        print("(ningún video)")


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
        if d["estado"] == "publicado" and not d.get("post_id"):
            avisos.append(f"{et}: publicado sin enlace o id (quedó confirmado solo con un motivo)")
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

    s = sub.add_parser("video-atributo", help="Cambia atributos de un video (reabre la aptitud si estaba firmada)")
    s.add_argument("video")
    s.add_argument("--attr", action="append", metavar="CLAVE=VALOR", required=True)
    s.set_defaults(fn=cmd_video_atributo)

    s = sub.add_parser("pub-nueva", help="Crea la publicación de un video en una red")
    s.add_argument("video")
    s.add_argument("--red", required=True)
    s.add_argument("--titulo", help="obligatorio en YouTube")
    s.add_argument("--caption")
    s.add_argument("--hashtags", help="separados por coma")
    s.add_argument("--fecha-sugerida")
    s.add_argument("--programador", choices=sorted(PROGRAMADORES))
    s.set_defaults(fn=cmd_pub_nueva)

    s = sub.add_parser("pub-editar", help="Edita campos de una publicación (no el estado)")
    s.add_argument("pub")
    for c in sorted(CAMPOS_EDITABLES):
        s.add_argument("--" + c.replace("_", "-"), dest=c)
    s.set_defaults(fn=cmd_pub_editar)

    s = sub.add_parser("pub-estado", help="Cambia el estado aplicando las reglas")
    s.add_argument("pub")
    s.add_argument("estado", choices=ESTADOS)
    s.add_argument("--motivo")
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

    s = sub.add_parser("validar", help="Revisa todas las fichas")
    s.set_defaults(fn=cmd_validar)
    return p


def main(argv=None):
    a = construir_parser().parse_args(argv)
    try:
        a.fn(encontrar_raiz(a.raiz), a)
    except Error as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
