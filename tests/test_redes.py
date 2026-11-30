import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import redes  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = self.tmp.name
        os.makedirs(os.path.join(self.raiz, "config"))
        self.escribir("config/marca.yaml", "redes: {}\n")
        os.environ["REDES_HOY"] = "2026-12-01"

    def escribir(self, rel, texto):
        with open(os.path.join(self.raiz, rel), "w", encoding="utf-8") as f:
            f.write(texto)

    def tearDown(self):
        os.environ.pop("REDES_HOY", None)
        self.tmp.cleanup()

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        code = 0
        with redirect_stdout(out), redirect_stderr(err):
            try:
                redes.main(["--raiz", self.raiz, *args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue().strip(), err.getvalue().strip()

    def video(self, musica="propia", firmar=True):
        code, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo de merengue", "--musica", musica)
        self.assertEqual(code, 0)
        if firmar:
            self.run_cli("video-aptitud", vid, "--firmar")
        return vid

    def pub(self, vid, red="instagram", caption="Hola"):
        code, pid, _ = self.run_cli("pub-nueva", vid, "--red", red, "--caption", caption)
        self.assertEqual(code, 0)
        return pid

    def estado(self, pid, e):
        return self.run_cli("pub-estado", pid, e)

    def ficha(self, pid):
        return redes.leer_ficha(os.path.join(self.raiz, "publicaciones", pid + ".md"))[0]


class TestFlujo(Base):
    def test_camino_feliz(self):
        pid = self.pub(self.video())
        self.assertEqual(self.estado(pid, "propuesto")[0], 0)
        self.assertEqual(self.estado(pid, "aprobado")[0], 0)
        self.assertEqual(self.ficha(pid)["aprobado_en"], "2026-12-01")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-05T19:00", "--programador", "zernio")
        self.assertEqual(self.estado(pid, "programado")[0], 0)
        self.assertEqual(self.estado(pid, "publicado")[0], 0)
        self.assertEqual(self.ficha(pid)["publicado_en"], "2026-12-01")

    def test_no_salta_estados(self):
        pid = self.pub(self.video())
        code, _, err = self.estado(pid, "programado")
        self.assertEqual(code, 2)
        self.assertIn("No se puede pasar", err)

    def test_aprobar_exige_aptitud(self):
        pid = self.pub(self.video(firmar=False))
        self.estado(pid, "propuesto")
        code, _, err = self.estado(pid, "aprobado")
        self.assertEqual(code, 2)
        self.assertIn("aptitud", err)

    def test_proponer_exige_caption(self):
        pid = self.pub(self.video(), caption="")
        code, _, err = self.estado(pid, "propuesto")
        self.assertEqual(code, 2)
        self.assertIn("caption", err)

    def test_programar_exige_fecha_y_programador(self):
        pid = self.pub(self.video())
        self.estado(pid, "propuesto")
        self.estado(pid, "aprobado")
        code, _, err = self.estado(pid, "programado")
        self.assertEqual(code, 2)
        self.assertIn("fecha_programada", err)
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-05")
        code, _, err = self.estado(pid, "programado")
        self.assertEqual(code, 2)
        self.assertIn("programador", err)

    def test_fecha_invalida(self):
        pid = self.pub(self.video())
        code, _, err = self.run_cli("pub-editar", pid, "--fecha-programada", "mañana")
        self.assertEqual(code, 2)
        self.assertIn("fecha_programada", err)

    def test_musica_invalida(self):
        code, _, _ = self.run_cli("video-nuevo", "--descripcion", "x", "--musica", "cualquiera")
        self.assertNotEqual(code, 0)

    def test_publicacion_duplicada(self):
        vid = self.video()
        self.pub(vid)
        code, _, err = self.run_cli("pub-nueva", vid, "--red", "instagram")
        self.assertEqual(code, 2)
        self.assertIn("Ya existe", err)

    def test_prefijo_de_id(self):
        pid = self.pub(self.video())
        code, out, _ = self.run_cli("pub-estado", pid[:10], "propuesto")
        self.assertEqual(code, 0, out)


class TestVencimiento(Base):
    def aprobar(self):
        pid = self.pub(self.video())
        self.estado(pid, "propuesto")
        self.estado(pid, "aprobado")
        return pid

    def test_vence_a_los_15_dias(self):
        pid = self.aprobar()
        os.environ["REDES_HOY"] = "2026-12-15"
        self.run_cli("vencer")
        self.assertEqual(self.ficha(pid)["estado"], "aprobado")
        os.environ["REDES_HOY"] = "2026-12-16"
        code, out, _ = self.run_cli("vencer")
        self.assertIn("1 vencidas", out)
        f = self.ficha(pid)
        self.assertEqual(f["estado"], "propuesto")
        self.assertEqual(f["aprobado_en"], "")

    def test_dry_run_no_cambia(self):
        pid = self.aprobar()
        os.environ["REDES_HOY"] = "2027-01-30"
        self.run_cli("vencer", "--dry-run")
        self.assertEqual(self.ficha(pid)["estado"], "aprobado")

    def test_programado_no_vence(self):
        pid = self.aprobar()
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-20", "--programador", "chrome")
        self.estado(pid, "programado")
        os.environ["REDES_HOY"] = "2027-03-01"
        self.run_cli("vencer")
        self.assertEqual(self.ficha(pid)["estado"], "programado")

    def test_plazo_configurable(self):
        self.escribir("config/plazos.yaml", "vencimiento_aprobado_dias: 3\n")
        pid = self.aprobar()
        os.environ["REDES_HOY"] = "2026-12-04"
        self.run_cli("vencer")
        self.assertEqual(self.ficha(pid)["estado"], "propuesto")


class TestValidar(Base):
    def test_todo_en_orden(self):
        self.pub(self.video())
        self.assertEqual(self.run_cli("validar")[0], 0)

    def test_detecta_edicion_a_mano(self):
        pid = self.pub(self.video(firmar=False))
        ruta = os.path.join(self.raiz, "publicaciones", pid + ".md")
        with open(ruta, encoding="utf-8") as f:
            txt = f.read().replace('estado: "entrada"', 'estado: "programado"')
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(txt)
        code, out, _ = self.run_cli("validar")
        self.assertEqual(code, 1)
        self.assertIn("sin fecha_programada", out)
        self.assertIn("sin aptitud", out)

    def test_ficha_con_valores_sin_comillas(self):
        pid = self.pub(self.video())
        ruta = os.path.join(self.raiz, "publicaciones", pid + ".md")
        with open(ruta, encoding="utf-8") as f:
            txt = f.read().replace('caption: "Hola"', "caption: Hola mundo")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(txt)
        self.assertEqual(self.ficha(pid)["caption"], "Hola mundo")


class TestAjustes(Base):
    def test_id_corto_de_listar_funciona(self):
        pid = self.pub(self.video())
        corto = pid[:8] + "-instagram"
        self.assertEqual(self.estado(corto, "propuesto")[0], 0)

    def test_ambiguo_sin_red_sugiere_agregarla(self):
        vid = self.video()
        self.pub(vid, "instagram")
        self.pub(vid, "tiktok")
        code, _, err = self.estado(vid[:8], "propuesto")
        self.assertEqual(code, 2)
        self.assertIn("publicaciones", err)
        self.assertIn("Agrega la red", err)

    def test_listar_muestra_descripcion(self):
        self.pub(self.video())
        self.assertIn("Ensayo de merengue", self.run_cli("listar")[1])

    def test_aviso_de_programada_atrasada(self):
        pid = self.pub(self.video())
        self.estado(pid, "propuesto")
        self.estado(pid, "aprobado")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-03", "--programador", "zernio")
        self.estado(pid, "programado")
        os.environ["REDES_HOY"] = "2026-12-10"
        code, out, _ = self.run_cli("validar")
        self.assertEqual(code, 0)
        self.assertIn("programada hace 7 días", out)

    def test_video_listar_y_sin_publicar(self):
        a = self.video()
        self.pub(a)
        self.video()
        self.assertEqual(len(self.run_cli("video-listar")[1].splitlines()), 2)
        sin = self.run_cli("video-listar", "--sin-publicar")[1].splitlines()
        self.assertEqual(len(sin), 1)
        self.assertIn("sin publicaciones", sin[0])


class TestFicha(Base):
    def test_roundtrip_unicode(self):
        ruta = os.path.join(self.raiz, "x.md")
        datos = {"a": "ñandú, “comillas” y \"dobles\"", "b": ["x", "y"], "c": {}, "d": 3}
        redes.escribir_ficha(ruta, datos, "cuerpo libre\n")
        leido, cuerpo = redes.leer_ficha(ruta)
        self.assertEqual(leido, datos)
        self.assertEqual(cuerpo.strip(), "cuerpo libre")

    def test_historial_registra_cambios(self):
        pid = self.pub(self.video())
        self.estado(pid, "propuesto")
        h = self.ficha(pid)["historial"]
        self.assertTrue(any("entrada -> propuesto" in x for x in h))


if __name__ == "__main__":
    unittest.main()
