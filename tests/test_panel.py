import http.client
import json
import os
import sys
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "iniciar-marca", "scripts"))
sys.path.insert(0, os.path.dirname(__file__))
import panel  # noqa: E402
import redes  # noqa: E402
from test_redes import Base  # noqa: E402


class BasePanel(Base):
    """Fichas reales escritas por redes.py; la confirmación por frase es la del panel (no se simula)."""

    def setUp(self):
        super().setUp()
        self._confirmar.stop()
        self._confirmar = mock.patch.object(redes, "confirmar_persona", redes.confirmar_persona)
        self._confirmar.start()
        self.escribir("config/marca.yaml", "nombre: Banda de prueba\nzona: America/Bogota\nredes:\n"
                      "  instagram: { handle: \"\", programador: zernio }\n  tiktok: { programador: manual }\n"
                      "lectura: { instagram: manual }\n")

    def tablero(self):
        return panel.construir_tablero(self.raiz)

    def aprobar_en_terminal(self, pid):
        """La persona aprueba en su terminal (la frase se prueba en test_redes)."""
        with mock.patch.object(redes, "confirmar_persona"):
            self.estado(pid, "aprobado")

    def tarjeta(self, clase, fid):
        return next(t for t in self.tablero()["tarjetas"] + self.tablero()["espacios"] if t["clase"] == clase and t["id"] == fid)

    def accion(self, clase, fid, accion, **valores):
        t = self.tarjeta(clase, fid)
        return panel.aplicar_accion(self.raiz, {"clase": clase, "id": fid, "accion": accion,
                                                "version": t["version"], "valores": valores})

    def video_firmado(self):
        _, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo", "--attr", "musica=propia")
        panel.ejecutar(self.raiz, ["video-aptitud", vid, "--firmar", "--por", "Marta"], f"firmo {vid[:8]}")
        return vid

    def idea(self, **extra):
        args = ["idea-nueva", "--titulo", "Detrás de cámaras", "--origen", "propia"]
        for k, v in extra.items():
            args += ["--" + k.replace("_", "-"), v]
        return self.run_cli(*args)[1]


class TestLectura(BasePanel):
    def test_columnas_por_estado(self):
        iid = self.idea()
        vid = self.video_firmado()
        _, suelto, _ = self.run_cli("video-nuevo", "--descripcion", "Sin publicar", "--attr", "musica=propia")
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        t = self.tablero()
        col = {x["id"]: x["columna"] for x in t["tarjetas"]}
        self.assertEqual(col[iid], "idea")
        self.assertEqual(col[suelto], "grabada")
        self.assertEqual(col[pid], "propuesta")
        self.assertNotIn(vid, col, "un video con publicación se ve por su publicación")
        self.assertEqual([c["id"] for c in t["columnas"]],
                         ["idea", "elegida", "grabada", "propuesta", "aprobada", "programada", "publicada"])
        self.assertEqual(t["marca"]["nombre"], "Banda de prueba")
        self.assertEqual(t["redes"], ["instagram", "tiktok"])

    def test_archivadas_y_publicadas_antiguas_no_se_muestran(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.run_cli("pub-estado", pid, "archivado")
        self.assertFalse(any(x["id"] == pid for x in self.tablero()["tarjetas"]))

    def test_tipo_sale_de_la_idea(self):
        iid = self.idea(tipo="reel", descripcion="Ensayo", gancho="¿Así suena?")
        vid = self.video_firmado()
        self.run_cli("idea-estado", iid, "convertida", "--video", vid)
        pid = self.pub(vid)
        self.assertEqual(self.tarjeta("publicacion", pid)["tipo"], "Reel")
        pid2 = self.run_cli("pub-nueva", self.video_firmado(), "--red", "tiktok", "--formato", "foto")[1]
        self.assertEqual(self.tarjeta("publicacion", pid2)["tipo"], "Imagen")

    def test_destinos_siguen_las_reglas(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        destinos = {a["destino"] for a in self.tarjeta("publicacion", pid)["acciones"]}
        self.assertIn("propuesta", destinos)
        self.assertNotIn("aprobada", destinos, "desde entrada no se salta a aprobada")
        self.estado(pid, "propuesto")
        aprobar = next(a for a in self.tarjeta("publicacion", pid)["acciones"] if a["id"] == "aprobar")
        frase = next(c for c in aprobar["campos"] if c["tipo"] == "frase")
        self.assertEqual(frase["esperado"], f"apruebo {vid[:8]}-instagram")

    def test_espacios_abiertos_en_el_calendario(self):
        self.run_cli("espacio-nuevo", "--fecha", "2026-12-05", "--red", "instagram", "--formato", "video", "--titulo", "Reel del ensayo")
        esp = self.tablero()["espacios"]
        self.assertEqual(len(esp), 1)
        self.assertEqual(esp[0]["titulo"], "Reel del ensayo")


class TestAcciones(BasePanel):
    def crear(self, **valores):
        return panel.aplicar_accion(self.raiz, {"clase": "nueva", "id": "idea", "accion": "nueva_idea",
                                                "version": "", "valores": valores})

    def test_editar_video_desde_el_panel_no_reabre_la_aptitud(self):
        vid = self.video_firmado()
        r = self.accion("video", vid, "editar", descripcion="Descripción real", drive_url="https://drive.google.com/x")
        self.assertIn("Video actualizado", r["mensaje"])
        d = redes.leer_ficha(os.path.join(self.raiz, "videos", vid + ".md"))[0]
        self.assertEqual(d["descripcion"], "Descripción real")
        self.assertEqual(d["drive_url"], "https://drive.google.com/x")
        self.assertEqual(d["aptitud"], "firmada")
        self.assertEqual(len(d["historial"]), 1)

    def test_crear_idea_desde_el_panel(self):
        antes = self.tablero()["version"]
        r = self.crear(titulo="Atardecer en la cabaña", tipo="reel", gancho="Mira esto", origen="propia")
        self.assertIn("Idea", r["mensaje"])
        t = self.tablero()
        self.assertNotEqual(t["version"], antes)  # el panel abierto la ve en el próximo sondeo
        nueva = [x for x in t["tarjetas"] if x["titulo"] == "Atardecer en la cabaña"]
        self.assertEqual(len(nueva), 1)
        self.assertEqual(nueva[0]["columna"], "idea")
        self.assertEqual(nueva[0]["tipo"], "Reel")

    def test_crear_idea_valida_campos(self):
        with self.assertRaises(panel.AccionError):
            self.crear(titulo="", origen="propia")
        with self.assertRaises(panel.AccionError):
            self.crear(titulo="X", origen="inventado")
        with self.assertRaises(panel.AccionError):
            panel.aplicar_accion(self.raiz, {"clase": "nueva", "id": "idea", "accion": "borrar_todo", "valores": {}})

    def test_aprobar_con_frase_correcta(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        r = self.accion("publicacion", pid, "aprobar", frase=f"  Apruebo {vid[:8]}-instagram ")
        self.assertIn("Aprobada", r["mensaje"])
        self.assertEqual(self.ficha(pid)["estado"], "aprobado")

    def test_frase_incorrecta_no_aprueba(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        with self.assertRaises(panel.AccionError) as e:
            self.accion("publicacion", pid, "aprobar", frase="si")
        self.assertIn("apruebo", str(e.exception))
        self.assertEqual(self.ficha(pid)["estado"], "propuesto")

    def test_nunca_pide_teclado_aunque_haya_terminal(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        with mock.patch.multiple(sys, stdin=mock.Mock(isatty=lambda: True)), \
                mock.patch("builtins.input", side_effect=AssertionError("no debe leer teclado")):
            with self.assertRaises(panel.AccionError):
                self.accion("publicacion", pid, "aprobar", frase="")

    def test_aprobar_firma_la_aptitud_en_el_mismo_paso(self):
        _, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo", "--attr", "musica=propia")
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        campos = [c["nombre"] for c in next(a for a in self.tarjeta("publicacion", pid)["acciones"] if a["id"] == "aprobar")["campos"]]
        self.assertEqual(campos, ["por", "frase_firma", "frase"])
        self.accion("publicacion", pid, "aprobar", por="Marta", frase_firma=f"firmo {vid[:8]}",
                    frase=f"apruebo {vid[:8]}-instagram")
        self.assertEqual(redes.cargar_video(self.raiz, vid)[1]["aptitud_por"], "Marta")
        self.assertEqual(self.ficha(pid)["estado"], "aprobado")

    def test_aprobado_en_la_terminal_se_ve_en_el_panel(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        antes = self.tablero()["version"]
        self.aprobar_en_terminal(pid)
        t = self.tablero()
        self.assertNotEqual(antes, t["version"])
        self.assertEqual(self.tarjeta("publicacion", pid)["columna"], "aprobada")
        self.assertNotIn("aprobar", [a["id"] for a in self.tarjeta("publicacion", pid)["acciones"]])

    def test_version_vieja_da_conflicto(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        vieja = self.tarjeta("publicacion", pid)["version"]
        self.run_cli("pub-editar", pid, "--caption", "Otro texto")
        with self.assertRaises(panel.AccionError) as e:
            panel.aplicar_accion(self.raiz, {"clase": "publicacion", "id": pid, "accion": "proponer",
                                             "version": vieja, "valores": {"caption": "x"}})
        self.assertEqual(e.exception.estado, 409)

    def test_accion_no_permitida(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        with self.assertRaises(panel.AccionError):
            self.accion("publicacion", pid, "publicar", fecha="2026-12-01", post_id="https://x")

    def test_falta_campo_obligatorio(self):
        vid = self.video_firmado()
        pid = self.pub(vid, caption="")
        with self.assertRaises(panel.AccionError) as e:
            self.accion("publicacion", pid, "proponer", caption="")
        self.assertIn("Caption", str(e.exception))

    def test_recorrido_completo(self):
        iid = self.idea()
        self.accion("idea", iid, "elegir", tipo="reel", descripcion="Ensayo del sábado", gancho="¿Así suena?")
        self.assertEqual(self.tarjeta("idea", iid)["columna"], "elegida")
        self.accion("idea", iid, "registrar_video", descripcion="Ensayo del sábado", attr_musica="propia")
        idea = redes.leer_ficha(os.path.join(self.raiz, "ideas", iid + ".md"))[0]
        self.assertEqual(idea["estado"], "convertida")
        vid = idea["video_id"]
        self.assertEqual(self.tarjeta("video", vid)["columna"], "grabada")
        self.accion("video", vid, "firmar", por="Marta", frase_firma=f"firmo {vid[:8]}")
        self.accion("video", vid, "crear_pub", red="instagram", formato="video", caption="Hola")
        pid = f"{vid}-instagram"
        self.assertEqual(self.ficha(pid)["estado"], "propuesto")
        self.assertEqual(self.tarjeta("publicacion", pid)["tipo"], "Reel")
        self.accion("publicacion", pid, "aprobar", frase=f"apruebo {vid[:8]}-instagram")
        self.accion("publicacion", pid, "programar", fecha_programada="2026-12-03T18:00", programador="zernio")
        self.assertEqual(self.ficha(pid)["estado"], "programado")
        self.accion("publicacion", pid, "publicar", post_id="https://instagram.com/p/x", fecha="2026-12-01")
        self.assertEqual(self.ficha(pid)["estado"], "publicado")
        self.assertEqual(self.tarjeta("publicacion", pid)["columna"], "publicada")

    def test_publicar_sin_enlace_exige_frase(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        self.aprobar_en_terminal(pid)
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-11-30", "--programador", "manual")
        self.estado(pid, "programado")
        with self.assertRaises(panel.AccionError):
            self.accion("publicacion", pid, "publicar", fecha="2026-11-30")
        self.accion("publicacion", pid, "publicar", fecha="2026-11-30", frase=f"salio {vid[:8]}-instagram")
        self.assertEqual(self.ficha(pid)["estado"], "publicado")

    def test_mover_fecha_en_calendario(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.run_cli("pub-editar", pid, "--fecha-sugerida", "2026-12-04T19:30")
        self.accion("publicacion", pid, "mover_fecha", fecha="2026-12-09")
        self.assertEqual(self.ficha(pid)["fecha_sugerida"], "2026-12-09T19:30")
        _, eid, _ = self.run_cli("espacio-nuevo", "--fecha", "2026-12-05", "--red", "instagram", "--formato", "video", "--titulo", "X")
        self.accion("espacio", eid, "mover_fecha", fecha="2026-12-06")
        self.assertEqual(redes.cargar_espacio(self.raiz, eid)[1]["fecha"], "2026-12-06")

    def test_descartar_idea(self):
        iid = self.idea()
        self.accion("idea", iid, "descartar")
        self.assertFalse(any(t["id"] == iid for t in self.tablero()["tarjetas"]))


class TestTema(BasePanel):
    def test_sin_visual_tema_neutro(self):
        css = panel.tema(self.raiz)
        self.assertIn("--marca: #3d4b5c", css)

    def test_color_claro_se_oscurece_para_botones(self):
        self.escribir("config/visual.json", json.dumps({"colores": [{"nombre": "Amarillo", "hex": "#FFD400", "rol": "principal"}],
                                                        "fuentes": [{"nombre": "Bebas Neue", "uso": "títulos"},
                                                                    {"nombre": "x;} body{color:red", "uso": "texto"}]}))
        css = panel.tema(self.raiz)
        valores = dict(l.strip().rstrip(";").split(": ", 1) for l in css.splitlines() if l.strip().startswith("--"))
        self.assertEqual(valores["--marca"], "#ffd400")
        self.assertGreaterEqual(panel.contraste(valores["--marca-boton"], valores["--marca-sobre"]), 4.5)
        self.assertGreaterEqual(panel.contraste(valores["--marca-tinta"], "#ffffff"), 4.5)
        self.assertIn('"Bebas Neue"', valores["--fuente-titulos"])
        self.assertNotIn("--fuente-texto", valores, "un nombre de fuente con caracteres raros se ignora")


class TestServidor(BasePanel):
    def setUp(self):
        super().setUp()
        self.srv = panel.crear_servidor(self.raiz, 0, "llave-de-prueba")
        self.puerto = self.srv.server_address[1]
        self.hilo = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.hilo.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def pedir(self, metodo, ruta, cuerpo=None, host=None, llave="llave-de-prueba", tipo="application/json"):
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        cab = {"Host": host or f"127.0.0.1:{self.puerto}"}
        if llave:
            cab["X-Panel-Token"] = llave
        datos = None
        if cuerpo is not None:
            datos = json.dumps(cuerpo).encode()
            cab["Content-Type"] = tipo
        c.request(metodo, ruta, body=datos, headers=cab)
        r = c.getresponse()
        out = (r.status, dict(r.getheaders()), r.read())
        c.close()
        return out

    def test_api_con_llave(self):
        estado, cab, cuerpo = self.pedir("GET", "/api/tablero")
        self.assertEqual(estado, 200)
        self.assertIn("default-src 'self'", cab["Content-Security-Policy"])
        self.assertEqual(json.loads(cuerpo)["marca"]["nombre"], "Banda de prueba")

    def test_sin_llave_o_llave_falsa(self):
        self.assertEqual(self.pedir("GET", "/api/tablero", llave="")[0], 401)
        self.assertEqual(self.pedir("GET", "/api/version", llave="otra")[0], 401)
        self.assertEqual(self.pedir("POST", "/api/accion", {"x": 1}, llave="otra")[0], 401)

    def test_host_ajeno_rechazado(self):
        self.assertEqual(self.pedir("GET", "/api/tablero", host="evil.example:80")[0], 421)

    def test_estaticos_y_recorrido_de_rutas(self):
        self.assertEqual(self.pedir("GET", "/", llave="")[0], 200)
        self.assertEqual(self.pedir("GET", "/js/main.js", llave="")[1]["Content-Type"], "text/javascript; charset=utf-8")
        self.assertEqual(self.pedir("GET", "/../panel.py", llave="")[0], 404)
        self.assertEqual(self.pedir("GET", "/%2e%2e/panel.py", llave="")[0], 404)
        self.assertEqual(self.pedir("GET", "/tema.css", llave="")[0], 200)

    def test_post_exige_json(self):
        self.assertEqual(self.pedir("POST", "/api/accion", {"x": 1}, tipo="text/plain")[0], 415)

    def test_accion_por_http(self):
        vid = self.video_firmado()
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        t = json.loads(self.pedir("GET", "/api/tablero")[2])
        version = next(x["version"] for x in t["tarjetas"] if x["id"] == pid)
        estado, _, cuerpo = self.pedir("POST", "/api/accion", {"clase": "publicacion", "id": pid, "accion": "aprobar",
                                                               "version": version, "valores": {"frase": "mal"}})
        self.assertEqual(estado, 400)
        estado, _, cuerpo = self.pedir("POST", "/api/accion", {"clase": "publicacion", "id": pid, "accion": "aprobar",
                                                               "version": version,
                                                               "valores": {"frase": f"apruebo {vid[:8]}-instagram"}})
        self.assertEqual(estado, 200, cuerpo)
        self.assertEqual(self.ficha(pid)["estado"], "aprobado")


class TestArranque(BasePanel):
    def test_sin_terminal_no_abre(self):
        with mock.patch.multiple(sys, stdin=mock.Mock(isatty=lambda: False)):
            code, _, err = self.run_cli("panel", "--no-abrir")
        self.assertEqual(code, 2)
        self.assertIn("no Claude", err)

    def test_salida_redirigida_no_abre(self):
        # En Windows NUL responde isatty() = True: también se exige la salida en terminal.
        with mock.patch.multiple(sys, stdin=mock.Mock(isatty=lambda: True)):
            code, _, err = self.run_cli("panel", "--no-abrir")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()


class TestArchivosDelPanelEnGit(unittest.TestCase):
    """Todo lo que index.html enlaza (link y script) tiene que viajar en el repo: si falta, el plugin
    publicado abre el panel roto (pasó con css/tokens.css, ignorado por la regla `*token*`)."""

    DINAMICAS = {"/tema.css"}  # las genera panel.py, no son archivos

    def test_enlaces_de_index_estan_en_git(self):
        import re
        import subprocess
        raiz_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        web = os.path.join(os.path.dirname(os.path.abspath(panel.__file__)), "panel-web")
        try:
            r = subprocess.run(["git", "ls-files", "--", os.path.relpath(web, raiz_repo)], cwd=raiz_repo,
                               capture_output=True, text=True, check=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("sin git: no se puede comprobar qué archivos viajan en el repo")
        en_git = {os.path.normpath(os.path.join(raiz_repo, x)) for x in r.stdout.splitlines()}
        with open(os.path.join(web, "index.html"), encoding="utf-8") as f:
            html = f.read()
        enlaces = re.findall(r'<link\b[^>]*\bhref="([^"]+)"', html) + re.findall(r'<script\b[^>]*\bsrc="([^"]+)"', html)
        self.assertTrue(enlaces)
        faltan = [e for e in enlaces if e.startswith("/") and e not in self.DINAMICAS
                  and os.path.normpath(os.path.join(web, e.lstrip("/"))) not in en_git]
        self.assertEqual(faltan, [], "index.html enlaza archivos que no están en git")
