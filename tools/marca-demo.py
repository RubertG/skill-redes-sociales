#!/usr/bin/env python3
"""Crea una marca de demostración para ver el panel (solo desarrollo).

Uso:  python tools/marca-demo.py RUTA_DESTINO

Escribe una marca ficticia ("Cabañas El Roble") con ideas, videos, publicaciones en
todos los estados y espacios del calendario, todo a través de redes.py. Copia redes.py,
panel.py, panel-web/ y el lanzador «Abrir panel», como haría iniciar-marca.
La carpeta destino debe no existir o estar vacía.
"""
import json
import os
import shutil
import sys
from datetime import date, timedelta

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "iniciar-marca", "scripts")
sys.path.insert(0, SCRIPTS)
import redes  # noqa: E402

MARCA_YAML = """nombre: Cabañas El Roble
mcp: ""
zona: America/Bogota
redes:
  instagram: { handle: "@cabanaselroble", tipo: empresa, programador: manual }
  tiktok:    { handle: "@cabanaselroble", tipo: empresa, programador: manual }
  facebook:  { handle: "cabanaselroble", programador: manual }
lectura: { instagram: manual, facebook: manual, tiktok: manual }
"""
ATRIBUTOS = {"atributos": [
    {"clave": "personas", "pregunta": "¿Salen personas reconocibles?", "obligatorio": True,
     "opciones": ["no", "si_con_permiso", "si_sin_permiso"], "bloquea": ["si_sin_permiso"]},
]}
VISUAL = {
    "colores": [{"nombre": "Verde roble", "hex": "#2F5D3A", "rol": "principal"},
                {"nombre": "Ámbar fogata", "hex": "#C98A2B", "rol": "acento"},
                {"nombre": "Lino", "hex": "#F4EFE6", "rol": "fondo"}],
    "fuentes": [{"nombre": "Georgia", "uso": "títulos"}],
    "logos": [{"clave": "principal", "archivo": "assets/logos/principal.svg", "uso": "fondo claro; mínimo 80 px"}],
    "estilo": {"descripcion": "Luz cálida de tarde, madera y bosque.", "evitar": ["filtros fríos"]},
    "plataformas": {},
}
LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="30" fill="#2F5D3A"/>'
        '<path d="M32 12 16 36h10l-8 12h28l-8-12h10z" fill="#F4EFE6"/><rect x="29" y="48" width="6" height="6" fill="#C98A2B"/></svg>')


def cli(raiz, *args, frase=None):
    out, _ = run(raiz, list(args), frase)
    return out.splitlines()[-1] if out else ""


def run(raiz, args, frase):
    import io
    from contextlib import redirect_stderr, redirect_stdout
    o, e = io.StringIO(), io.StringIO()
    with redirect_stdout(o), redirect_stderr(e):
        a = redes.construir_parser().parse_args(["--raiz", raiz, *args])
        if frase is None:
            a.fn(raiz, a)
        else:
            with redes.con_frase(frase):
                a.fn(raiz, a)
    return o.getvalue().strip(), e.getvalue().strip()


def escribir(raiz, rel, texto):
    ruta = os.path.join(raiz, rel)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


def video(raiz, desc, firmar=True, personas="no"):
    vid = cli(raiz, "video-nuevo", "--descripcion", desc, "--attr", f"personas={personas}")
    if firmar:
        cli(raiz, "video-aptitud", vid, "--firmar", "--por", "Laura", frase=f"firmo {vid[:8]}")
    return vid


def pub(raiz, vid, red, caption, fecha="", formato="video", titulo=""):
    args = ["pub-nueva", vid, "--red", red, "--formato", formato, "--caption", caption]
    if fecha:
        args += ["--fecha-sugerida", fecha]
    if titulo:
        args += ["--titulo", titulo]
    return cli(raiz, *args)


def idea(raiz, titulo, tipo, descripcion="", gancho="", origen="propia"):
    args = ["idea-nueva", "--titulo", titulo, "--origen", origen, "--tipo", tipo]
    if descripcion:
        args += ["--descripcion", descripcion]
    if gancho:
        args += ["--gancho", gancho]
    return cli(raiz, *args)


def crear(raiz):
    hoy = date.today()
    d = lambda n: (hoy + timedelta(days=n)).isoformat()  # noqa: E731
    escribir(raiz, "config/marca.yaml", MARCA_YAML)
    escribir(raiz, "config/atributos.json", json.dumps(ATRIBUTOS, ensure_ascii=False, indent=2))
    escribir(raiz, "config/visual.json", json.dumps(VISUAL, ensure_ascii=False, indent=2))
    escribir(raiz, "assets/logos/principal.svg", LOGO)

    # Ideas
    idea(raiz, "Amanecer con niebla desde la terraza", "reel", "Timelapse del valle al amanecer.", "¿Te despertarías con esta vista?")
    idea(raiz, "Receta de chocolate caliente de la casa", "carrusel", "Paso a paso en 6 imágenes.")
    idea(raiz, "Preguntas frecuentes antes de reservar", "historia")
    iid = idea(raiz, "Recorrido por la cabaña familiar", "reel", "Recorrido en un plano secuencia.", "Esto es lo que incluye por noche")
    cli(raiz, "idea-estado", iid, "elegida")
    iid2 = idea(raiz, "Fogata bajo las estrellas", "reel", "Noche de fogata con música suave.", "El plan del sábado")
    cli(raiz, "idea-estado", iid2, "elegida")

    # Grabadas: un video sin publicación (aptitud pendiente) y una publicación en entrada
    iid3 = idea(raiz, "Sendero del río en 30 segundos", "short", "Caminata corta al río.", "A 5 minutos de tu cabaña")
    v = video(raiz, "Sendero del río: caminata de 30 s hasta la cascada", firmar=False)
    cli(raiz, "idea-estado", iid3, "convertida", "--video", v)
    v = video(raiz, "Desayuno campesino servido en la terraza")
    pub(raiz, v, "facebook", "", d(6), formato="foto")

    # Propuestas
    iid4 = idea(raiz, "Antes y después de la remodelación", "reel", "Comparación del baño nuevo.", "No vas a creer el antes")
    v = video(raiz, "Antes y después: baño remodelado de la cabaña 2")
    cli(raiz, "idea-estado", iid4, "convertida", "--video", v)
    p = pub(raiz, v, "instagram", "Así quedó el baño de la cabaña 2 ✨ ¿Cuál te gusta más?", d(3))
    cli(raiz, "pub-estado", p, "propuesto")
    p = pub(raiz, v, "tiktok", "Antes y después en 15 segundos", d(4))
    cli(raiz, "pub-estado", p, "propuesto")
    v = video(raiz, "Huéspedes en el jacuzzi al atardecer", firmar=False, personas="si_con_permiso")
    p = pub(raiz, v, "instagram", "El mejor plan después de la caminata 🌄", d(5))
    cli(raiz, "pub-estado", p, "propuesto")

    # Aprobada
    v = video(raiz, "Clip de la chimenea encendida (loop)")
    p = pub(raiz, v, "instagram", "Modo invierno: activado 🔥", d(2), formato="historia")
    cli(raiz, "pub-estado", p, "propuesto")
    cli(raiz, "pub-estado", p, "aprobado", frase=f"apruebo {v[:8]}-instagram")

    # Programadas
    v = video(raiz, "Tour de la cabaña doble con vista al lago")
    p = pub(raiz, v, "instagram", "Tu escapada de fin de semana empieza aquí 🛶", d(1))
    cli(raiz, "pub-estado", p, "propuesto")
    cli(raiz, "pub-estado", p, "aprobado", frase=f"apruebo {v[:8]}-instagram")
    cli(raiz, "pub-editar", p, "--fecha-programada", d(1) + "T18:30", "--programador", "manual")
    cli(raiz, "pub-estado", p, "programado")
    p = pub(raiz, v, "facebook", "Tu escapada de fin de semana empieza aquí", d(1))
    cli(raiz, "pub-estado", p, "propuesto")
    cli(raiz, "pub-estado", p, "aprobado", frase=f"apruebo {v[:8]}-facebook")
    cli(raiz, "pub-editar", p, "--fecha-programada", d(-1) + "T19:00", "--programador", "manual")
    cli(raiz, "pub-estado", p, "programado")

    # Publicadas
    for n, (desc, red, cap) in enumerate([("Reseña de una pareja que volvió por tercera vez", "instagram", "Gracias, Ana y Julián 💚"),
                                          ("Paseo a caballo por el bosque", "tiktok", "¿Te animas? 🐴")]):
        v = video(raiz, desc)
        p = pub(raiz, v, red, cap, d(-4 - n * 3))
        cli(raiz, "pub-estado", p, "propuesto")
        cli(raiz, "pub-estado", p, "aprobado", frase=f"apruebo {v[:8]}-{red}")
        cli(raiz, "pub-editar", p, "--fecha-programada", d(-4 - n * 3), "--programador", "manual",
            "--post-id", f"https://{red}.com/p/demo{n}")
        cli(raiz, "pub-estado", p, "programado")
        cli(raiz, "pub-estado", p, "publicado", "--fecha", d(-4 - n * 3))

    # Espacios del calendario
    cli(raiz, "espacio-nuevo", "--fecha", d(7), "--red", "instagram", "--formato", "video", "--titulo", "Reel de fin de año")
    cli(raiz, "espacio-nuevo", "--fecha", d(9), "--red", "tiktok", "--formato", "video", "--titulo", "Tendencia de la semana")
    cli(raiz, "espacio-nuevo", "--fecha", d(12), "--red", "facebook", "--formato", "carrusel", "--titulo", "Tarifas de enero",
        "--nota", "Confirmar precios con Laura")

    # Herramientas, como las copia iniciar-marca
    tools = os.path.join(raiz, "tools")
    os.makedirs(tools, exist_ok=True)
    shutil.copy2(os.path.join(SCRIPTS, "redes.py"), tools)
    shutil.copy2(os.path.join(SCRIPTS, "panel.py"), tools)
    shutil.copytree(os.path.join(SCRIPTS, "panel-web"), os.path.join(tools, "panel-web"))
    for n in os.listdir(os.path.join(SCRIPTS, "lanzadores")):
        shutil.copy2(os.path.join(SCRIPTS, "lanzadores", n), raiz)


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    raiz = os.path.abspath(sys.argv[1])
    if os.path.exists(raiz) and os.listdir(raiz):
        print(f"{raiz} no está vacía.")
        sys.exit(1)
    os.makedirs(raiz, exist_ok=True)
    crear(raiz)
    print(f"Marca de demostración creada en {raiz}\nÁbrela con doble clic en «Abrir panel.cmd» o con: python tools/redes.py panel")


if __name__ == "__main__":
    main()
