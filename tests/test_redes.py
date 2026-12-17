import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stdout, redirect_stderr

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "iniciar-marca", "scripts"))
import redes  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = self.tmp.name
        os.makedirs(os.path.join(self.raiz, "config"))
        self.escribir("config/marca.yaml", "redes: {}\n")
        self.escribir("config/atributos.json", json.dumps({"atributos": [
            {"clave": "musica", "pregunta": "¿Qué música suena?", "obligatorio": True,
             "opciones": ["propia", "adaptacion", "ajena", "sin_musica"],
             "avisos": {"ajena": "No se puede promocionar con música licenciada."}}]}))
        os.environ["REDES_HOY"] = "2026-12-01"
        # La confirmación en terminal se prueba aparte (TestConfirmacionPersona).
        self._confirmar = mock.patch.object(redes, "confirmar_persona")
        self._confirmar.start()

    def escribir(self, rel, texto):
        with open(os.path.join(self.raiz, rel), "w", encoding="utf-8") as f:
            f.write(texto)

    def tearDown(self):
        self._confirmar.stop()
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
        code, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo de merengue", "--attr", f"musica={musica}")
        self.assertEqual(code, 0)
        if firmar:
            self.run_cli("video-aptitud", vid, "--firmar", "--por", "Marta")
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
        self.run_cli("pub-editar", pid, "--post-id", "https://ejemplo/post/1")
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

    def test_atributo_con_opcion_invalida(self):
        code, _, err = self.run_cli("video-nuevo", "--descripcion", "x", "--attr", "musica=cualquiera")
        self.assertEqual(code, 2)
        self.assertIn("debe ser uno de", err)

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


class TestControlHumano(Base):
    def programar(self, pid):
        self.estado(pid, "propuesto")
        self.estado(pid, "aprobado")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-05", "--programador", "manual")
        self.estado(pid, "programado")

    def test_publicado_exige_enlace_o_motivo(self):
        pid = self.pub(self.video())
        self.programar(pid)
        code, _, err = self.estado(pid, "publicado")
        self.assertEqual(code, 2)
        self.assertIn("--post-id", err)
        code, _, _ = self.run_cli("pub-estado", pid, "publicado", "--motivo", "Marta confirmó que ya salió")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("validar")
        self.assertIn("Todo en orden", out)

    def test_firmar_exige_por(self):
        code, vid, _ = self.run_cli("video-nuevo", "--descripcion", "x", "--attr", "musica=propia")
        code, _, err = self.run_cli("video-aptitud", vid, "--firmar")
        self.assertEqual(code, 2)
        self.assertIn("--por", err)

    def test_quien_firmo_queda_en_la_ficha(self):
        vid = self.video()
        d = redes.leer_ficha(os.path.join(self.raiz, "videos", vid + ".md"))[0]
        self.assertEqual(d["aptitud_por"], "Marta")


class TestBloqueos(Base):
    def setUp(self):
        super().setUp()
        self.escribir("config/atributos.json", json.dumps({"atributos": [
            {"clave": "permiso", "pregunta": "¿Permiso de quienes salen?", "obligatorio": True,
             "opciones": ["ninguna_persona", "escrito", "verbal", "sin_permiso"],
             "avisos": {"verbal": "Pide confirmación por escrito."},
             "bloquea": ["sin_permiso"]}]}))

    def nuevo(self, valor):
        return self.run_cli("video-nuevo", "--descripcion", "Recorrido", "--attr", f"permiso={valor}")

    def test_no_se_puede_firmar_con_valor_bloqueante(self):
        _, vid, _ = self.nuevo("sin_permiso")
        code, _, err = self.run_cli("video-aptitud", vid, "--firmar", "--por", "Marta")
        self.assertEqual(code, 2)
        self.assertIn("permiso=sin_permiso", err)

    def test_valor_con_aviso_si_se_puede_firmar(self):
        _, vid, _ = self.nuevo("verbal")
        code, _, _ = self.run_cli("video-aptitud", vid, "--firmar", "--por", "Marta")
        self.assertEqual(code, 0)

    def test_cambiar_atributo_reabre_la_aptitud_y_desbloquea(self):
        _, vid, _ = self.nuevo("verbal")
        self.run_cli("video-aptitud", vid, "--firmar", "--por", "Marta")
        code, out, _ = self.run_cli("video-atributo", vid, "--attr", "permiso=escrito")
        self.assertEqual(code, 0)
        self.assertIn("firmarla de nuevo", out)
        d = redes.leer_ficha(os.path.join(self.raiz, "videos", vid + ".md"))[0]
        self.assertEqual(d["aptitud"], "pendiente")
        self.assertEqual(d["atributos"]["permiso"], "escrito")

    def test_cambiar_a_bloqueante_impide_aprobar(self):
        _, vid, _ = self.nuevo("escrito")
        self.run_cli("video-aptitud", vid, "--firmar", "--por", "Marta")
        pid = self.pub(vid)
        self.estado(pid, "propuesto")
        self.run_cli("video-atributo", vid, "--attr", "permiso=sin_permiso")
        code, _, err = self.estado(pid, "aprobado")
        self.assertEqual(code, 2)
        self.assertIn("bloquean", err)


class TestTitulo(Base):
    def test_youtube_exige_titulo_para_proponer(self):
        pid = self.pub(self.video(), red="youtube")
        code, _, err = self.estado(pid, "propuesto")
        self.assertEqual(code, 2)
        self.assertIn("título", err)
        self.run_cli("pub-editar", pid, "--titulo", "Hora loca")
        self.assertEqual(self.estado(pid, "propuesto")[0], 0)

    def test_otras_redes_no_lo_exigen(self):
        pid = self.pub(self.video(), red="tiktok")
        self.assertEqual(self.estado(pid, "propuesto")[0], 0)


class TestAtributosPorMarca(Base):
    def test_obligatorio_faltante(self):
        code, _, err = self.run_cli("video-nuevo", "--descripcion", "x")
        self.assertEqual(code, 2)
        self.assertIn("musica", err)

    def test_atributo_desconocido(self):
        code, _, err = self.run_cli("video-nuevo", "--descripcion", "x", "--attr", "musica=propia", "--attr", "precio=alto")
        self.assertEqual(code, 2)
        self.assertIn("desconocido", err)

    def test_aviso_se_muestra_por_stderr_y_el_id_sigue_limpio(self):
        code, out, err = self.run_cli("video-nuevo", "--descripcion", "x", "--attr", "musica=ajena")
        self.assertEqual(code, 0)
        self.assertIn("licenciada", err)
        self.assertNotIn("Aviso", out)

    def test_marca_sin_atributos_no_exige_nada(self):
        os.remove(os.path.join(self.raiz, "config", "atributos.json"))
        code, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Casa de dos pisos en Chinácota")
        self.assertEqual(code, 0)
        code, _, err = self.run_cli("video-nuevo", "--descripcion", "x", "--attr", "musica=propia")
        self.assertEqual(code, 2)
        self.assertIn("no define atributos", err)

    def test_otra_marca_define_sus_propios_atributos(self):
        self.escribir("config/atributos.json", json.dumps({"atributos": [
            {"clave": "personas_en_cuadro", "pregunta": "¿Aparecen personas?", "obligatorio": True,
             "opciones": ["ninguna", "con_permiso", "sin_permiso"],
             "avisos": {"sin_permiso": "No publicar: falta permiso."}},
            {"clave": "datos_verificados", "pregunta": "¿Precio y medidas verificados?", "opciones": ["si", "no"]}]}))
        code, _, _ = self.run_cli("video-nuevo", "--descripcion", "Recorrido cabaña", "--attr", "personas_en_cuadro=ninguna", "--attr", "datos_verificados=si")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("video-listar")
        self.assertIn("personas_en_cuadro=ninguna", out)
        self.assertNotIn("musica", out)

    def test_comando_atributos(self):
        code, out, _ = self.run_cli("atributos")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["atributos"][0]["clave"], "musica")

    def test_json_roto(self):
        self.escribir("config/atributos.json", "{no es json")
        code, _, err = self.run_cli("video-nuevo", "--descripcion", "x")
        self.assertEqual(code, 2)
        self.assertIn("JSON", err)


class TestIdeas(Base):
    def idea(self, titulo="Gancho de la pregunta", **kw):
        args = ["idea-nueva", "--titulo", titulo, "--origen", kw.get("origen", "propia")]
        return self.run_cli(*args)

    COMPLETA = ["--tipo", "reel", "--descripcion", "La bailarina enseña el paso básico", "--gancho", "Nadie te enseña esto"]

    def test_crear_listar_y_cambiar_estado(self):
        code, iid, _ = self.idea()
        self.assertEqual(code, 0)
        self.assertIn("Gancho", self.run_cli("idea-listar")[1])
        self.assertEqual(self.run_cli("idea-editar", iid[:8], *self.COMPLETA)[0], 0)
        self.assertEqual(self.run_cli("idea-estado", iid[:8], "elegida")[0], 0)
        self.assertEqual(self.run_cli("idea-estado", iid[:8], "archivada")[0], 0)
        code, _, err = self.run_cli("idea-estado", iid[:8], "nueva")
        self.assertEqual(code, 2)
        self.assertIn("No se puede pasar", err)

    def test_tope_de_ideas_vivas(self):
        self.escribir("config/plazos.yaml", "topes: { ideas: 2, pendientes: 10 }\n")
        self.idea("a"); self.idea("b")
        code, _, err = self.idea("c")
        self.assertEqual(code, 2)
        self.assertIn("tope 2", err)

    def test_descartada_libera_cupo(self):
        self.escribir("config/plazos.yaml", "topes: { ideas: 1 }\n")
        _, iid, _ = self.idea("a")
        self.run_cli("idea-estado", iid, "descartada")
        self.assertEqual(self.idea("b")[0], 0)

    def test_convertida_exige_video_existente(self):
        _, iid, _ = self.idea()
        code, _, err = self.run_cli("idea-estado", iid, "convertida")
        self.assertEqual(code, 2)
        self.assertIn("--video", err)
        vid = self.video()
        self.assertEqual(self.run_cli("idea-estado", iid, "convertida", "--video", vid[:8])[0], 0)

    def test_origen_invalido(self):
        code, _, _ = self.run_cli("idea-nueva", "--titulo", "x", "--origen", "inventado")
        self.assertNotEqual(code, 0)

    def ficha_idea(self, iid):
        return redes.leer_ficha(os.path.join(self.raiz, "ideas", iid + ".md"))[0]

    def test_idea_completa_guarda_todo_y_deriva_formato(self):
        code, iid, _ = self.run_cli("idea-nueva", "--titulo", "Paso básico", "--origen", "propia", *self.COMPLETA,
                                    "--duracion", "15 s", "--desarrollo", "3-8 s: lento; 8-13 s: a ritmo",
                                    "--remate", "Guárdalo y practícalo", "--que-grabar", "Sala de ensayo, 10 min",
                                    "--texto", "¿Lo intentas? Escríbenos")
        self.assertEqual(code, 0)
        d = self.ficha_idea(iid)
        self.assertEqual(d["tipo"], "reel")
        self.assertEqual(d["formato"], "video")
        self.assertEqual(d["descripcion"], "La bailarina enseña el paso básico")
        self.assertEqual(d["duracion"], "15 s")
        self.assertEqual(d["desarrollo"], "3-8 s: lento; 8-13 s: a ritmo")
        self.assertEqual(d["remate"], "Guárdalo y practícalo")
        self.assertEqual(d["que_grabar"], "Sala de ensayo, 10 min")
        self.assertEqual(d["texto_borrador"], "¿Lo intentas? Escríbenos")
        self.assertIn("reel", self.run_cli("idea-listar")[1])
        _, hid, _ = self.run_cli("idea-nueva", "--titulo", "Previa", "--origen", "propia", "--tipo", "historia")
        self.assertEqual(self.ficha_idea(hid)["formato"], "historia")
        _, lid, _ = self.run_cli("idea-nueva", "--titulo", "Show", "--origen", "propia", "--tipo", "video_largo")
        self.assertEqual(self.ficha_idea(lid)["formato"], "video")

    def test_tipo_invalido(self):
        code, _, _ = self.run_cli("idea-nueva", "--titulo", "x", "--origen", "propia", "--tipo", "pelicula")
        self.assertNotEqual(code, 0)

    def test_elegida_exige_tipo_descripcion_y_gancho(self):
        _, iid, _ = self.run_cli("idea-nueva", "--titulo", "x", "--origen", "propia", "--gancho", "g")
        code, _, err = self.run_cli("idea-estado", iid, "elegida")
        self.assertEqual(code, 2)
        self.assertIn("tipo", err)
        self.assertIn("descripcion", err)
        self.assertNotIn("gancho", err)
        self.assertIn("idea-editar", err)
        self.assertEqual(self.ficha_idea(iid)["estado"], "nueva")
        self.assertEqual(self.run_cli("idea-estado", iid, "descartada")[0], 0)

    def test_idea_editar(self):
        _, iid, _ = self.idea()
        code, out, _ = self.run_cli("idea-editar", iid[:8], "--tipo", "carrusel", "--que-grabar", "Fotos del ensayo")
        self.assertEqual(code, 0)
        d = self.ficha_idea(iid)
        self.assertEqual((d["tipo"], d["formato"], d["que_grabar"]), ("carrusel", "carrusel", "Fotos del ensayo"))
        self.assertEqual(self.run_cli("idea-editar", iid[:8])[0], 2)


class TestEventos(Base):
    def test_solo_futuros_activos_y_ventana(self):
        self.run_cli("evento-nuevo", "--titulo", "Pasado", "--fecha", "2026-11-20")
        self.run_cli("evento-nuevo", "--titulo", "Cercano", "--fecha", "2026-12-05", "--lugar", "Pamplona")
        self.run_cli("evento-nuevo", "--titulo", "Lejano", "--fecha", "2027-02-01")
        _, out, _ = self.run_cli("evento-listar")
        self.assertNotIn("Pasado", out)
        self.assertIn("Cercano · Pamplona", out)
        _, out, _ = self.run_cli("evento-listar", "--dias", "14")
        self.assertIn("Cercano", out)
        self.assertNotIn("Lejano", out)
        self.assertIn("Pasado", self.run_cli("evento-listar", "--todos")[1])

    def test_cancelado_no_aparece(self):
        _, eid, _ = self.run_cli("evento-nuevo", "--titulo", "Puente", "--fecha", "2026-12-08")
        self.run_cli("evento-estado", eid, "cancelado")
        self.assertIn("sin eventos", self.run_cli("evento-listar")[1])

    def test_fecha_invalida(self):
        code, _, err = self.run_cli("evento-nuevo", "--titulo", "x", "--fecha", "pronto")
        self.assertEqual(code, 2)


class TestConsultas(Base):
    def test_registrar_y_resumir(self):
        os.makedirs(os.path.join(self.raiz, "seguimiento"))
        self.run_cli("consulta-registrar", "--canal", "whatsapp", "--origen", "reel de la feria", "--fecha", "2026-11-30")
        self.run_cli("consulta-registrar", "--canal", "llamada", "--fecha", "2026-11-26")
        self.run_cli("consulta-registrar", "--canal", "whatsapp", "--fecha", "2026-09-01")
        code, out, _ = self.run_cli("consulta-resumen", "--semanas", "4")
        self.assertEqual(code, 0)
        self.assertIn("2 consultas", out)
        self.assertIn("whatsapp: 1", out)
        self.assertIn("sin dato: 1", out)

    def test_conserva_comas_y_comillas(self):
        self.run_cli("consulta-registrar", "--canal", "whatsapp", "--nota", 'dijo "hola", y preguntó fechas')
        filas = redes.leer_consultas(self.raiz)
        self.assertEqual(filas[0]["nota"], 'dijo "hola", y preguntó fechas')

    def test_publicacion_inexistente(self):
        self.pub(self.video())
        code, _, err = self.run_cli("consulta-registrar", "--canal", "x", "--publicacion", "zzzzzzzz-instagram")
        self.assertEqual(code, 2)


class TestMetricasYPuntaje(Base):
    def test_metricas_solo_si_publicada(self):
        pid = self.pub(self.video())
        code, _, err = self.run_cli("pub-metricas", pid, "--set", "vistas=100")
        self.assertEqual(code, 2)
        self.assertIn("ya publicadas", err)

    def test_metricas_numericas(self):
        pid = self.pub(self.video())
        self.estado(pid, "propuesto"); self.estado(pid, "aprobado")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-05", "--programador", "manual")
        self.estado(pid, "programado")
        self.run_cli("pub-estado", pid, "publicado", "--motivo", "confirmado")
        self.run_cli("pub-metricas", pid, "--set", "vistas=1500", "--set", "likes=80.5", "--set", "nota=bien")
        m = self.ficha(pid)["metricas"]
        self.assertEqual(m["vistas"], 1500)
        self.assertEqual(m["likes"], 80.5)
        self.assertEqual(m["nota"], "bien")

    def test_puntaje_estudiar_y_mirar_e_ignorar(self):
        hist = "1000,1000,1000,1000,1000,1000,1000,1000"
        self.assertEqual(json.loads(self.run_cli("puntaje", "--vistas", "6000", "--historial", hist)[1])["veredicto"], "estudiar")
        self.assertEqual(json.loads(self.run_cli("puntaje", "--vistas", "3500", "--historial", hist)[1])["veredicto"], "mirar")
        self.assertEqual(json.loads(self.run_cli("puntaje", "--vistas", "1500", "--historial", hist)[1])["veredicto"], "ignorar")

    def test_puntaje_usa_la_mediana_no_el_promedio(self):
        out = json.loads(self.run_cli("puntaje", "--vistas", "5000", "--historial", "100,100,100,100,100,100,100,100000")[1])
        self.assertEqual(out["mediana_historial"], 100)

    def test_puntaje_historial_corto_y_aviso(self):
        out = json.loads(self.run_cli("puntaje", "--vistas", "100", "--historial", "10,20,30")[1])
        self.assertTrue(any("corto" in a for a in out["avisos"]))
        self.assertEqual(self.run_cli("puntaje", "--vistas", "1", "--historial", "10,20")[0], 2)

    def test_puntaje_alerta_de_interaccion(self):
        hist = "1000,1000,1000,1000,1000,1000,1000,1000"
        inter = "80,80,80,80,80,80,80,80"
        out = json.loads(self.run_cli("puntaje", "--vistas", "20000", "--historial", hist,
                                      "--interacciones", "300", "--historial-interacciones", inter)[1])
        self.assertTrue(any("poca interacción" in a for a in out["avisos"]))

    def test_puntaje_funciona_sin_marca(self):
        # no exige config/marca.yaml
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            redes.main(["--raiz", "/ruta/que/no/existe", "puntaje", "--vistas", "10", "--historial", "1,2,3"])
        self.assertIn("puntaje", out.getvalue())


class TestPodaYFormato(Base):
    def test_poda_lista_lo_viejo(self):
        self.escribir("config/plazos.yaml", "poda_ideas_dias: 30\narchivo_publicaciones_dias: 90\npurga_interacciones_dias: 30\n")
        self.run_cli("idea-nueva", "--titulo", "Vieja", "--origen", "propia")
        os.environ["REDES_HOY"] = "2027-01-15"
        self.run_cli("idea-nueva", "--titulo", "Reciente", "--origen", "propia")
        os.makedirs(os.path.join(self.raiz, "interacciones"))
        self.escribir("interacciones/viejo.md", "x")
        os.utime(os.path.join(self.raiz, "interacciones", "viejo.md"), (0, 0))
        code, out, _ = self.run_cli("poda-listar", "--json")
        res = json.loads(out)
        self.assertEqual([i["titulo"] for i in res["ideas"]], ["Vieja"])
        self.assertEqual(len(res["interacciones"]), 1)

    def test_historia_no_exige_caption(self):
        code, pid, _ = self.run_cli("pub-nueva", self.video(), "--red", "instagram", "--formato", "historia")
        self.assertEqual(code, 0)
        self.assertEqual(self.estado(pid, "propuesto")[0], 0)

    def test_video_si_exige_caption(self):
        pid = self.pub(self.video(), caption="")
        self.assertEqual(self.estado(pid, "propuesto")[0], 2)

    def test_formato_invalido(self):
        pid = self.pub(self.video())
        self.assertEqual(self.run_cli("pub-editar", pid, "--formato", "podcast")[0], 2)


class TestAjustesPrueba2(Base):
    def test_puntaje_dudoso_con_poca_interaccion(self):
        hist = "1000,1000,1000,1000,1000,1000,1000,1000"
        out = json.loads(self.run_cli("puntaje", "--vistas", "20000", "--historial", hist,
                                      "--interacciones", "300", "--historial-interacciones", "80,80,80,80,80,80,80,80")[1])
        self.assertEqual(out["veredicto"], "dudoso")
        self.assertEqual(out["veredicto_por_vistas"], "estudiar")

    def test_video_evento_validado_y_completo(self):
        code, _, err = self.run_cli("video-nuevo", "--descripcion", "x", "--evento", "NOEXISTE")
        self.assertEqual(code, 2)
        _, eid, _ = self.run_cli("evento-nuevo", "--titulo", "Mercado", "--fecha", "2026-12-05")
        _, vid, _ = self.run_cli("video-nuevo", "--descripcion", "x", "--attr", "musica=propia", "--evento", eid[:8])
        self.assertEqual(self.run_cli("video-listar")[0], 0)
        self.assertEqual(redes.leer_ficha(os.path.join(self.raiz, "videos", vid + ".md"))[0]["evento_id"], eid)

    def test_carpeta_vacia_dice_sin_videos(self):
        os.makedirs(os.path.join(self.raiz, "videos"), exist_ok=True)
        self.assertIn("(sin videos)", self.run_cli("video-listar")[1])

    def test_consulta_con_tipo(self):
        self.run_cli("consulta-registrar", "--canal", "whatsapp", "--tipo", "pedido", "--fecha", "2026-11-30")
        self.run_cli("consulta-registrar", "--canal", "whatsapp", "--tipo", "pregunta de precio", "--fecha", "2026-11-30")
        out = self.run_cli("consulta-resumen")[1]
        self.assertIn("pedido: 1", out)
        self.assertTrue(open(os.path.join(self.raiz, "seguimiento", "consultas.csv")).readline().startswith("fecha,canal,tipo,"))

    def test_texto_en_pantalla_de_historia(self):
        code, pid, _ = self.run_cli("pub-nueva", self.video(), "--red", "instagram", "--formato", "historia", "--texto-en-pantalla", "Este sábado, 6 am")
        self.assertEqual(code, 0)
        self.assertEqual(self.ficha(pid)["texto_pantalla"], "Este sábado, 6 am")
        self.assertEqual(self.run_cli("pub-editar", pid, "--texto-en-pantalla", "Nuevo")[0], 0)

    def test_poda_incluye_elegidas_y_estancadas(self):
        self.escribir("config/plazos.yaml", "poda_ideas_dias: 30\n")
        _, iid, _ = self.run_cli("idea-nueva", "--titulo", "Vieja elegida", "--origen", "propia",
                                 "--tipo", "reel", "--descripcion", "d", "--gancho", "g")
        self.run_cli("idea-estado", iid, "elegida")
        self.pub(self.video())
        os.environ["REDES_HOY"] = "2027-03-01"
        res = json.loads(self.run_cli("poda-listar", "--json")[1])
        self.assertEqual(len(res["ideas"]), 1)
        self.assertEqual(len(res["estancadas"]), 1)


class TestIdentidadVisual(Base):
    def visual(self, **cambios):
        v = {"colores": [{"nombre": "Rojo", "hex": "#C8102E", "rol": "principal"}],
             "fuentes": [{"nombre": "Bebas Neue", "uso": "títulos"}],
             "logos": [{"clave": "principal", "archivo": "assets/logos/logo.png", "uso": "fondo oscuro"}],
             "estilo": {"descripcion": "Fotografía cálida, mucho contraste", "evitar": ["filtros pastel"]},
             "plataformas": {"canva": {}, "higgsfield": {}}}
        v.update(cambios)
        self.escribir("config/visual.json", json.dumps(v))
        os.makedirs(os.path.join(self.raiz, "assets", "logos"), exist_ok=True)
        self.escribir("assets/logos/logo.png", "x")

    def test_sin_archivo_pide_capturar(self):
        code, _, err = self.run_cli("visual-validar")
        self.assertEqual(code, 2)
        self.assertIn("identidad-visual", err)

    def test_validar_marca_lo_pendiente_por_plataforma(self):
        self.visual()
        code, out, _ = self.run_cli("visual-validar")
        self.assertEqual(code, 0)
        self.assertIn("pendiente en canva: falta brand_kit_id", out)
        self.assertIn("higgsfield: logos sin guardar", out)

    def test_errores_de_color_y_logo(self):
        self.visual(colores=[{"nombre": "Malo", "hex": "rojo"}])
        os.remove(os.path.join(self.raiz, "assets", "logos", "logo.png"))
        code, out, _ = self.run_cli("visual-validar")
        self.assertEqual(code, 1)
        self.assertIn("hex inválido", out)
        self.assertIn("no existe el archivo", out)

    def test_aprovisionar_y_resumen_por_plataforma(self):
        self.visual()
        self.run_cli("visual-id", "canva", "brand_kit_id", "BAF123")
        code, _, err = self.run_cli("visual-resumen", "--plataforma", "canva")
        self.assertEqual(code, 2)
        self.assertIn("logos sin subir", err)
        self.assertEqual(self.run_cli("visual-id", "canva", "logos.principal", "MA999")[0], 0)
        code, out, _ = self.run_cli("visual-resumen", "--plataforma", "canva")
        self.assertEqual(code, 0)
        self.assertIn("#C8102E", out)
        self.assertIn("BAF123", out)
        self.assertIn("Evitar: filtros pastel", out)

    def test_resumen_general_no_exige_plataforma(self):
        self.visual()
        code, out, _ = self.run_cli("visual-resumen")
        self.assertEqual(code, 0)
        self.assertIn("Bebas Neue", out)

    def test_plataforma_no_usada_por_la_marca(self):
        self.visual(plataformas={"canva": {}})
        code, _, err = self.run_cli("visual-resumen", "--plataforma", "higgsfield")
        self.assertEqual(code, 2)
        self.assertIn("no tiene higgsfield", err)

    def test_plataforma_invalida(self):
        self.visual()
        self.assertNotEqual(self.run_cli("visual-id", "photoshop", "x", "y")[0], 0)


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


class TestEspacios(Base):
    def espacio(self, fecha="2026-12-10", red="instagram", titulo="Ensayo abierto", *extra):
        code, eid, err = self.run_cli("espacio-nuevo", "--fecha", fecha, "--red", red, "--titulo", titulo, *extra)
        self.assertEqual(code, 0, err)
        return eid

    def ficha_espacio(self, eid):
        return redes.leer_ficha(os.path.join(self.raiz, "espacios", eid + ".md"))[0]

    def test_crear_listar_y_editar(self):
        eid = self.espacio()
        d = self.ficha_espacio(eid)
        self.assertEqual((d["estado"], d["red"], d["formato"], d["pub_id"], d["calendario_evento_id"]),
                         ("abierto", "instagram", "video", "", ""))
        _, out, _ = self.run_cli("espacio-listar")
        self.assertIn("Ensayo abierto", out)
        code, _, _ = self.run_cli("espacio-editar", eid[:8], "--fecha", "2026-12-12T18:00", "--calendario-evento-id", "cal1")
        self.assertEqual(code, 0)
        d = self.ficha_espacio(eid)
        self.assertEqual((d["fecha"], d["calendario_evento_id"]), ("2026-12-12T18:00", "cal1"))

    def test_errores_de_entrada(self):
        code, _, err = self.run_cli("espacio-nuevo", "--fecha", "pronto", "--red", "instagram", "--titulo", "x")
        self.assertEqual(code, 2)
        self.assertIn("fecha", err)
        code, _, err = self.run_cli("espacio-nuevo", "--fecha", "2026-12-10", "--red", "instagram", "--titulo", "x", "--evento", "noexiste")
        self.assertEqual(code, 2)
        eid = self.espacio()
        code, _, err = self.run_cli("espacio-editar", eid)
        self.assertEqual(code, 2)
        self.assertIn("ningún campo", err)

    def test_origen_idea(self):
        _, iid, _ = self.run_cli("idea-nueva", "--titulo", "Detrás de cámaras", "--origen", "propia")
        eid = self.espacio("2026-12-10", "instagram", "Detrás de cámaras", "--idea", iid[:8])
        self.assertEqual(self.ficha_espacio(eid)["idea_id"], iid)

    def test_cubrir_reutiliza_evento_del_calendario(self):
        eid = self.espacio("2026-12-10T19:00")
        self.run_cli("espacio-editar", eid, "--calendario-evento-id", "cal1")
        pid = self.pub(self.video())
        code, out, err = self.run_cli("espacio-cubrir", eid, pid)
        self.assertEqual(code, 0, err)
        e, p = self.ficha_espacio(eid), self.ficha(pid)
        self.assertEqual((e["estado"], e["pub_id"], e["calendario_evento_id"]), ("cubierto", pid, ""))
        self.assertEqual((p["calendario_evento_id"], p["fecha_sugerida"]), ("cal1", "2026-12-10T19:00"))

    def test_cubrir_no_pisa_evento_ni_fecha_de_la_publicacion(self):
        eid = self.espacio()
        self.run_cli("espacio-editar", eid, "--calendario-evento-id", "cal1")
        vid = self.video()
        _, pid, _ = self.run_cli("pub-nueva", vid, "--red", "instagram", "--caption", "x", "--fecha-sugerida", "2026-12-11")
        self.run_cli("pub-editar", pid, "--calendario-evento-id", "cal2")
        self.run_cli("espacio-cubrir", eid, pid)
        e, p = self.ficha_espacio(eid), self.ficha(pid)
        self.assertEqual((p["calendario_evento_id"], p["fecha_sugerida"]), ("cal2", "2026-12-11"))
        self.assertEqual(e["calendario_evento_id"], "cal1")  # queda para cerrarlo

    def test_cubrir_reglas(self):
        eid = self.espacio(red="tiktok")
        pid = self.pub(self.video())
        code, _, err = self.run_cli("espacio-cubrir", eid, pid)
        self.assertEqual(code, 2)
        self.assertIn("red", err)
        e1, e2 = self.espacio(), self.espacio()
        self.assertEqual(self.run_cli("espacio-cubrir", e1, pid)[0], 0)
        code, _, err = self.run_cli("espacio-cubrir", e2, pid)
        self.assertEqual(code, 2)
        self.assertIn("ya cubre", err)
        code, _, err = self.run_cli("espacio-cubrir", e1, pid)
        self.assertEqual(code, 2)
        self.assertIn("abierto", err)

    def test_estados(self):
        eid = self.espacio()
        pid = self.pub(self.video())
        self.run_cli("espacio-cubrir", eid, pid)
        code, _, err = self.run_cli("espacio-estado", eid, "cancelado")
        self.assertEqual(code, 2)
        self.assertIn("cubierto", err)
        self.assertEqual(self.run_cli("espacio-estado", eid, "abierto")[0], 0)
        e = self.ficha_espacio(eid)
        self.assertEqual((e["estado"], e["pub_id"]), ("abierto", ""))
        self.assertEqual(self.run_cli("espacio-estado", eid, "cancelado", "--motivo", "se cayó")[0], 0)
        self.assertEqual(self.ficha_espacio(eid)["estado"], "cancelado")
        _, out, _ = self.run_cli("espacio-listar")
        self.assertNotIn("Ensayo", out)
        _, out, _ = self.run_cli("espacio-listar", "--todos")
        self.assertIn("Ensayo", out)

    def test_pub_guarda_evento_del_calendario(self):
        pid = self.pub(self.video())
        self.assertEqual(self.ficha(pid)["calendario_evento_id"], "")
        self.assertEqual(self.run_cli("pub-editar", pid, "--calendario-evento-id", "cal9")[0], 0)
        self.assertEqual(self.ficha(pid)["calendario_evento_id"], "cal9")
        self.run_cli("pub-editar", pid, "--caption", "Otro")  # lo de antes sigue igual
        self.assertEqual(self.ficha(pid)["caption"], "Otro")

    def test_validar_avisa_espacios_sin_material(self):
        self.espacio("2026-11-28", titulo="Pasado")
        self.espacio("2026-12-03", titulo="Cercano")
        self.espacio("2026-12-20", titulo="Lejano")
        code, out, _ = self.run_cli("validar")
        self.assertEqual(code, 0)
        self.assertIn("Pasado", out)
        self.assertIn("ya pasó", out)
        self.assertIn("Cercano", out)
        self.assertIn("sin material", out)
        self.assertNotIn("Lejano", out)

    def test_validar_problema_si_la_publicacion_no_existe(self):
        eid = self.espacio()
        pid = self.pub(self.video())
        self.run_cli("espacio-cubrir", eid, pid)
        os.remove(os.path.join(self.raiz, "publicaciones", pid + ".md"))
        code, out, _ = self.run_cli("validar")
        self.assertEqual(code, 1)
        self.assertIn("no existe", out)

    def test_calendario_listar(self):
        self.escribir("config/marca.yaml", "redes: {}\nzona: America/Bogota\n")
        abierto = self.espacio("2026-12-10", titulo="Tentativo")
        cancelado = self.espacio("2026-12-11", titulo="Se cayó")
        self.run_cli("espacio-editar", cancelado, "--calendario-evento-id", "calX")
        self.run_cli("espacio-estado", cancelado, "cancelado")
        cubierto = self.espacio("2026-12-12", titulo="Cubierto")
        vid = self.video()
        pid = self.pub(vid)
        self.run_cli("espacio-cubrir", cubierto, pid)
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-12T18:00", "--programador", "manual",
                     "--calendario-evento-id", "calP")
        for e in ("propuesto", "aprobado", "programado"):
            self.assertEqual(self.estado(pid, e)[0], 0)
        self.espacio("2027-03-01", titulo="Muy lejos")
        code, out, err = self.run_cli("calendario-listar", "--json")
        self.assertEqual(code, 0, err)
        r = json.loads(out)
        self.assertEqual(r["zona"], "America/Bogota")
        por_id = {x["id"]: x for x in r["eventos"]}
        self.assertEqual(set(por_id), {abierto, pid})
        self.assertEqual((por_id[abierto]["estado"], por_id[abierto]["accion"], por_id[abierto]["todo_el_dia"]),
                         ("tentativo", "crear", True))
        self.assertIn("Tentativo", por_id[abierto]["titulo"])
        self.assertEqual((por_id[pid]["estado"], por_id[pid]["accion"], por_id[pid]["fecha"], por_id[pid]["todo_el_dia"]),
                         ("confirmado", "revisar", "2026-12-12T18:00", False))
        self.assertEqual([(x["id"], x["calendario_evento_id"]) for x in r["cerrar"]], [(cancelado, "calX")])

    def test_calendario_listar_texto_vacio(self):
        code, out, _ = self.run_cli("calendario-listar")
        self.assertEqual(code, 0)
        self.assertIn("(nada para el calendario)", out)

    def ics(self, *args):
        code, out, err = self.run_cli("calendario-ics", *args)
        self.assertEqual(code, 0, err)
        ruta = os.path.join(self.raiz, "calendario", "calendario.ics")
        with open(ruta, encoding="utf-8", newline="") as f:
            return out, f.read()

    def test_calendario_ics(self):
        self.escribir("config/marca.yaml", "redes: {}\nzona: America/Bogota\n")
        abierto = self.espacio("2026-12-10", titulo="Tentativo")
        vid = self.video()
        pid = self.pub(vid, caption="Hola, mundo; línea")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-12T18:00", "--programador", "manual")
        for e in ("propuesto", "aprobado", "programado"):
            self.assertEqual(self.estado(pid, e)[0], 0)
        self.espacio("2027-03-01", titulo="Muy lejos")
        out, ics = self.ics()
        self.assertIn("2 evento", out)
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n"))
        self.assertEqual(ics.count("BEGIN:VEVENT"), 2)
        # espacio de día completo: fecha sin hora y fin al día siguiente
        self.assertIn("DTSTART;VALUE=DATE:20261210", ics)
        self.assertIn("DTEND;VALUE=DATE:20261211", ics)
        # publicación con hora, 30 minutos: 18:00 Bogotá (UTC-5) = 23:00 UTC; sin datos de zonas, hora local con TZID
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo("America/Bogota")
            self.assertIn("DTSTART:20261212T230000Z", ics)
            self.assertIn("DTEND:20261212T233000Z", ics)
        except Exception:
            self.assertIn("DTSTART;TZID=America/Bogota:20261212T180000", ics)
            self.assertIn("DTEND;TZID=America/Bogota:20261212T183000", ics)
        # uid estable por ficha, para que reimportar actualice y no duplique
        self.assertIn(f"UID:{abierto}@redes-sociales", ics)
        self.assertIn(f"UID:{pid}@redes-sociales", ics)
        self.assertIn("STATUS:TENTATIVE", ics)
        self.assertIn("STATUS:CONFIRMED", ics)
        self.assertNotIn("Muy lejos", ics)
        # texto escapado y líneas de 75 octetos como máximo
        self.assertIn("Hola\\, mundo\\; línea", ics.replace("\r\n ", ""))
        for linea in ics.split("\r\n"):
            self.assertLessEqual(len(linea.encode("utf-8")), 75)

    def test_calendario_ics_es_estable_y_no_toca_las_fichas(self):
        self.espacio("2026-12-10", titulo="Tentativo")
        _, a = self.ics()
        _, b = self.ics()
        self.assertEqual(a, b)

    def test_calendario_ics_salida_propia_y_vacio(self):
        destino = os.path.join(self.raiz, "otro.ics")
        code, out, _ = self.run_cli("calendario-ics", "--salida", destino)
        self.assertEqual(code, 0)
        self.assertIn("0 evento", out)
        with open(destino, encoding="utf-8", newline="") as f:
            self.assertEqual(f.read().count("BEGIN:VEVENT"), 0)


class Respuesta:
    def __init__(self, texto):
        self.texto = texto

    def read(self):
        return self.texto.encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestWhatsapp(Base):
    def setUp(self):
        super().setUp()
        self.env = {"REDES_WHATSAPP_TELEFONO": "+573001234567", "REDES_CALLMEBOT_APIKEY": "clave-secreta"}
        self.urls = []

    def activar(self, canal="callmebot"):
        self.escribir("config/marca.yaml", f"redes: {{}}\nwhatsapp: {{ canal: {canal} }}\n")

    def publicada(self, post_id="https://ejemplo/post/1", red="instagram"):
        pid = self.pub(self.video(), red=red)
        self.estado(pid, "propuesto")
        self.estado(pid, "aprobado")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-05T19:00", "--programador", "zernio")
        self.estado(pid, "programado")
        if post_id:
            self.run_cli("pub-editar", pid, "--post-id", post_id)
            self.assertEqual(self.estado(pid, "publicado")[0], 0)
        else:
            self.run_cli("pub-estado", pid, "publicado", "--motivo", "Marta confirmó")
        return pid

    def enviar(self, *args, respuesta="Message queued. You will receive it in a few seconds."):
        def falso(url, timeout=None):
            self.urls.append(url)
            return Respuesta(respuesta)
        with mock.patch.dict(os.environ, self.env), mock.patch.object(redes.urllib.request, "urlopen", falso):
            return self.run_cli(*args)

    def test_apagado_por_defecto(self):
        self.publicada()
        code, _, err = self.enviar("aviso-publicadas", "--enviar")
        self.assertEqual(code, 2)
        self.assertIn("WhatsApp está desactivado", err)
        self.assertEqual(self.urls, [])

    def test_vista_previa_sin_enviar(self):
        pid = self.publicada()
        otra = self.pub(self.video(), red="tiktok")
        code, out, _ = self.run_cli("aviso-publicadas")
        self.assertEqual(code, 0)
        self.assertIn("https://ejemplo/post/1", out)
        self.assertIn("[IG]", out)
        self.assertNotIn(otra, out)
        self.assertEqual(self.ficha(pid).get("avisado_en", ""), "")

    def test_callmebot_envia_y_marca(self):
        self.activar()
        pid = self.publicada()
        sin_enlace = self.publicada(post_id="", red="tiktok")
        code, out, _ = self.enviar("aviso-publicadas", "--enviar")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.urls), 1)
        url = self.urls[0]
        self.assertTrue(url.startswith("https://api.callmebot.com/whatsapp.php?"))
        q = redes.urllib.parse.parse_qs(redes.urllib.parse.urlsplit(url).query)
        self.assertEqual(q["phone"], ["+573001234567"])
        self.assertEqual(q["apikey"], ["clave-secreta"])
        self.assertIn("https://ejemplo/post/1", q["text"][0])
        self.assertIn("sin enlace", q["text"][0])
        self.assertEqual(self.ficha(pid)["avisado_en"], "2026-12-01")
        self.assertEqual(self.ficha(sin_enlace)["avisado_en"], "2026-12-01")
        self.assertIn("2 publicación(es)", out)
        code, out, _ = self.enviar("aviso-publicadas", "--enviar")
        self.assertEqual(code, 0)
        self.assertIn("nada nuevo", out)
        self.assertEqual(len(self.urls), 1)

    def test_callmebot_sin_credenciales(self):
        self.activar()
        pid = self.publicada()
        self.env = {}
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("REDES_CALLMEBOT_APIKEY", None)
            os.environ.pop("REDES_WHATSAPP_TELEFONO", None)
            code, _, err = self.enviar("aviso-publicadas", "--enviar")
        self.assertEqual(code, 2)
        self.assertIn("REDES_CALLMEBOT_APIKEY", err)
        self.assertEqual(self.urls, [])
        self.assertEqual(self.ficha(pid).get("avisado_en", ""), "")

    def test_callmebot_falla_no_marca_ni_muestra_la_clave(self):
        self.activar()
        pid = self.publicada()
        code, _, err = self.enviar("aviso-publicadas", "--enviar", respuesta="APIKey is invalid")
        self.assertEqual(code, 2)
        self.assertIn("CallMeBot", err)
        self.assertNotIn("clave-secreta", err)
        self.assertEqual(self.ficha(pid).get("avisado_en", ""), "")

    def test_manual_da_enlace_wa_me(self):
        self.activar("manual")
        pid = self.publicada()
        code, out, _ = self.enviar("aviso-publicadas", "--enviar")
        self.assertEqual(code, 0)
        self.assertIn("https://wa.me/573001234567?text=", out)
        self.assertEqual(self.urls, [])
        self.assertEqual(self.ficha(pid)["avisado_en"], "2026-12-01")

    def idea(self):
        code, iid, _ = self.run_cli("idea-nueva", "--titulo", "Paso básico en 15 s", "--formato", "video",
                                    "--origen", "propia", "--gancho", "Nadie te enseña esto")
        self.assertEqual(code, 0)
        return iid

    def test_aviso_ideas(self):
        iid = self.idea()
        self.run_cli("idea-editar", iid, "--tipo", "video_largo", "--duracion", "8 min",
                     "--descripcion", "Ensayo completo comentado", "--que-grabar", "Sala, trípode")
        code, out, _ = self.run_cli("aviso-ideas", iid[:8])
        self.assertEqual(code, 0)
        self.assertIn("Paso básico en 15 s", out)
        self.assertIn("Gancho: Nadie te enseña esto", out)
        self.assertIn("Tipo: Video largo · 8 min", out)
        self.assertIn("De qué trata: Ensayo completo comentado", out)
        self.assertIn("Qué grabar: Sala, trípode", out)
        code, _, err = self.enviar("aviso-ideas", iid, "--enviar")
        self.assertEqual(code, 2)
        self.assertIn("WhatsApp está desactivado", err)
        self.activar()
        code, out, _ = self.enviar("aviso-ideas", iid, "--enviar")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.urls), 1)
        self.assertIn("Nadie te enseña esto", redes.urllib.parse.parse_qs(redes.urllib.parse.urlsplit(self.urls[0]).query)["text"][0])

    def test_comentario_o_bloque(self):
        self.escribir("config/marca.yaml", "redes: {}\nwhatsapp: {}  # canal: callmebot\n")
        self.assertEqual(redes.leer_canal_whatsapp(self.raiz), "")
        self.escribir("config/marca.yaml", "redes: {}\nwhatsapp:\n  canal: manual\nzona: America/Bogota\n")
        self.assertEqual(redes.leer_canal_whatsapp(self.raiz), "manual")
        self.escribir("config/marca.yaml", "whatsapp:\nzona: x\ncalendario: { canal: callmebot }\n")
        self.assertEqual(redes.leer_canal_whatsapp(self.raiz), "")

    def test_fallo_parcial_marca_solo_lo_enviado(self):
        self.activar()
        pids = [self.publicada(post_id="https://ejemplo/post/" + "x" * 150) for _ in range(12)]
        respuestas = iter(["Message queued"] + ["APIKey is invalid"] * 20)

        def falso(url, timeout=None):
            self.urls.append(url)
            return Respuesta(next(respuestas))
        with mock.patch.dict(os.environ, self.env), mock.patch.object(redes.urllib.request, "urlopen", falso):
            code, _, err = self.run_cli("aviso-publicadas", "--enviar")
        self.assertEqual(code, 2)
        self.assertNotIn("+573001234567", err)
        marcadas = [p for p in pids if self.ficha(p).get("avisado_en")]
        self.assertTrue(0 < len(marcadas) < len(pids))
        enviado = redes.urllib.parse.parse_qs(redes.urllib.parse.urlsplit(self.urls[0]).query)["text"][0]
        self.assertEqual(len(marcadas), enviado.count("[IG]"))

    def test_idea_larga_no_se_recorta(self):
        iid = self.idea()
        ruta = os.path.join(self.raiz, "ideas", iid + ".md")
        with open(ruta, "a", encoding="utf-8") as f:
            f.write("A" * 2500 + "FIN")
        self.activar()
        code, _, _ = self.enviar("aviso-ideas", iid, "--enviar")
        self.assertEqual(code, 0)
        textos = [redes.urllib.parse.parse_qs(redes.urllib.parse.urlsplit(u).query)["text"][0] for u in self.urls]
        self.assertGreater(len(textos), 1)
        self.assertIn("FIN", "".join(textos))
        self.assertTrue(all(len(t) <= redes.LIMITE_MENSAJE for t in textos))

    def test_mensajes_largos_se_parten(self):
        self.activar()
        for _ in range(12):
            self.publicada(post_id="https://ejemplo/post/" + "x" * 150)
        code, out, _ = self.enviar("aviso-publicadas", "--enviar")
        self.assertEqual(code, 0, out)
        self.assertGreater(len(self.urls), 1)
        for u in self.urls:
            texto = redes.urllib.parse.parse_qs(redes.urllib.parse.urlsplit(u).query)["text"][0]
            self.assertLessEqual(len(texto), redes.LIMITE_MENSAJE)


class TestFechaReal(Base):
    def preparar(self, prog="2026-11-28T19:00"):
        pid = self.pub(self.video())
        self.estado(pid, "propuesto")
        self.estado(pid, "aprobado")
        self.run_cli("pub-editar", pid, "--fecha-programada", prog, "--programador", "manual", "--post-id", "x")
        self.estado(pid, "programado")
        return pid

    def test_guarda_fecha_real_y_desfase(self):
        pid = self.preparar()
        code, out, _ = self.run_cli("pub-estado", pid, "publicado", "--fecha", "2026-11-30T20:15")
        self.assertEqual(code, 0)
        f = self.ficha(pid)
        self.assertEqual(f["publicado_en"], "2026-11-30T20:15")
        self.assertEqual(f["desfase_dias"], 2)
        self.assertIn("2 días después", out)
        self.assertIn("2 días después", f["historial"][-1])

    def test_a_tiempo_sin_aviso(self):
        pid = self.preparar("2026-12-01T09:00")
        code, out, _ = self.estado(pid, "publicado")
        self.assertEqual(code, 0)
        self.assertEqual(self.ficha(pid)["desfase_dias"], 0)
        self.assertNotIn("Aviso", out)

    def test_antes_de_lo_programado(self):
        pid = self.preparar("2026-12-03")
        _, out, _ = self.estado(pid, "publicado")
        self.assertIn("2 días antes", out)

    def test_rechaza_fecha_futura_o_mala(self):
        pid = self.preparar()
        code, _, err = self.run_cli("pub-estado", pid, "publicado", "--fecha", "2026-12-02")
        self.assertEqual(code, 2)
        self.assertIn("futura", err)
        code, _, _ = self.run_cli("pub-estado", pid, "publicado", "--fecha", "ayer")
        self.assertEqual(code, 2)
        self.assertEqual(self.ficha(pid)["estado"], "programado")

    def test_fecha_solo_con_publicado(self):
        pid = self.preparar()
        code, _, err = self.run_cli("pub-estado", pid, "fallido", "--fecha", "2026-11-30")
        self.assertEqual(code, 2)
        self.assertIn("--fecha", err)


class TestConfirmacionPersona(Base):
    """WEB-93: la persona confirma en el chat, el panel o la terminal; sin frase ni terminal."""

    def setUp(self):
        super().setUp()
        self._confirmar.stop()
        self._confirmar = mock.patch.object(redes, "confirmar_persona", redes.confirmar_persona)
        self._confirmar.start()

    def sin_terminal(self, *args):
        # En Windows NUL responde isatty() = True: se fija sin terminal y se prohíbe leer teclado.
        with mock.patch.multiple(sys, stdin=mock.Mock(isatty=lambda: False)), \
                mock.patch("builtins.input", side_effect=AssertionError("no debe leer teclado")):
            return self.run_cli(*args)

    def video_firmado(self):
        _, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo", "--attr", "musica=propia")
        self.sin_terminal("video-aptitud", vid, "--firmar", "--por", "Marta", "--via", "chat")
        return vid

    def propuesta(self):
        pid = self.pub(self.video_firmado())
        self.estado(pid, "propuesto")
        return pid

    def test_firma_desde_el_chat_sin_terminal(self):
        _, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo", "--attr", "musica=propia")
        code, out, _ = self.sin_terminal("video-aptitud", vid, "--firmar", "--por", "Marta", "--via", "chat")
        self.assertEqual(code, 0)
        self.assertIn("aptitud=firmada", out)
        v = redes.cargar_video(self.raiz, vid)[1]
        self.assertEqual((v["aptitud"], v["aptitud_por"], v["aptitud_via"]), ("firmada", "Marta", "chat"))

    def test_firmar_sin_nombre_no_firma(self):
        _, vid, _ = self.run_cli("video-nuevo", "--descripcion", "Ensayo", "--attr", "musica=propia")
        code, _, err = self.sin_terminal("video-aptitud", vid, "--firmar")
        self.assertEqual(code, 2)
        self.assertIn("--por", err)
        self.assertEqual(redes.cargar_video(self.raiz, vid)[1]["aptitud"], "pendiente")

    def test_cambiar_atributos_borra_la_via_de_la_firma(self):
        vid = self.video_firmado()
        self.run_cli("video-atributo", vid, "--attr", "musica=adaptacion")
        v = redes.cargar_video(self.raiz, vid)[1]
        self.assertEqual((v["aptitud"], v["aptitud_por"], v["aptitud_via"]), ("pendiente", "", ""))

    def test_aprobar_sin_nombre_no_aprueba(self):
        pid = self.propuesta()
        code, _, err = self.sin_terminal("pub-estado", pid, "aprobado")
        self.assertEqual(code, 2)
        self.assertIn("--por", err)
        self.assertEqual(self.ficha(pid)["estado"], "propuesto")

    def test_aprobar_desde_el_chat_guarda_quien_y_por_donde(self):
        pid = self.propuesta()
        code, out, _ = self.sin_terminal("pub-estado", pid, "aprobado", "--por", "Marta", "--via", "chat")
        self.assertEqual(code, 0)
        self.assertIn("-> aprobado", out)
        f = self.ficha(pid)
        self.assertEqual((f["estado"], f["aprobado_en"]), ("aprobado", "2026-12-01"))
        self.assertEqual(f["historial"][-1], "2026-12-01 propuesto -> aprobado (confirmó Marta vía chat)")

    def test_en_la_terminal_no_pide_frase(self):
        pid = self.propuesta()
        with mock.patch.multiple(sys, stdin=mock.Mock(isatty=lambda: True)), \
                mock.patch("builtins.input", side_effect=AssertionError("no debe leer teclado")):
            code, _, _ = self.run_cli("pub-estado", pid, "aprobado", "--por", "Marta")
        self.assertEqual(code, 0)
        self.assertIn("confirmó Marta vía terminal", self.ficha(pid)["historial"][-1])

    def test_via_desconocida_se_rechaza(self):
        pid = self.propuesta()
        code, _, _ = self.sin_terminal("pub-estado", pid, "aprobado", "--por", "Marta", "--via", "correo")
        self.assertEqual(code, 2)
        self.assertEqual(self.ficha(pid)["estado"], "propuesto")

    def test_reprogramar_no_pide_nombre(self):
        pid = self.propuesta()
        self.sin_terminal("pub-estado", pid, "aprobado", "--por", "Marta", "--via", "chat")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-05", "--programador", "manual")
        self.estado(pid, "programado")
        code, _, _ = self.sin_terminal("pub-estado", pid, "aprobado", "--motivo", "cambia la fecha")
        self.assertEqual(code, 0)
        self.assertEqual(self.ficha(pid)["historial"][-1], "2026-12-01 programado -> aprobado (cambia la fecha)")

    def test_publicado_sin_enlace_pide_nombre(self):
        pid = self.propuesta()
        self.sin_terminal("pub-estado", pid, "aprobado", "--por", "Marta", "--via", "chat")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-01", "--programador", "manual")
        self.estado(pid, "programado")
        code, _, err = self.sin_terminal("pub-estado", pid, "publicado", "--motivo", "Marta confirmó")
        self.assertEqual(code, 2)
        self.assertIn("--por", err)
        self.assertEqual(self.ficha(pid)["estado"], "programado")
        code, _, _ = self.sin_terminal("pub-estado", pid, "publicado", "--motivo", "Marta confirmó",
                                       "--por", "Marta", "--via", "chat")
        self.assertEqual(code, 0)
        self.assertIn("confirmó Marta vía chat", self.ficha(pid)["historial"][-1])

    def test_publicado_con_enlace_no_pide_nombre(self):
        pid = self.propuesta()
        self.sin_terminal("pub-estado", pid, "aprobado", "--por", "Marta", "--via", "chat")
        self.run_cli("pub-editar", pid, "--fecha-programada", "2026-12-01", "--programador", "manual",
                     "--post-id", "https://instagram.com/p/abc")
        self.estado(pid, "programado")
        code, _, _ = self.sin_terminal("pub-estado", pid, "publicado")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()


class TestVideoEditar(Base):
    def ficha_video(self, vid):
        return redes.leer_ficha(os.path.join(self.raiz, "videos", vid + ".md"))[0]

    def test_edita_cada_campo_de_texto(self):
        vid = self.video()
        _, eid, _ = self.run_cli("evento-nuevo", "--titulo", "Festival", "--fecha", "2026-12-20")
        casos = [("--descripcion", "descripcion", "Ensayo general con vestuario"),
                 ("--idea-central", "idea_central", "Así se prepara el festival"),
                 ("--origen", "origen", "propio"),
                 ("--ruta-local", "ruta_local", "D:/videos/ensayo.mp4"),
                 ("--drive-url", "drive_url", "https://drive.google.com/file/d/abc")]
        for opcion, campo, valor in casos:
            with self.subTest(campo=campo):
                code, out, _ = self.run_cli("video-editar", vid[:8], opcion, valor)
                self.assertEqual(code, 0)
                self.assertIn(campo, out)
                self.assertEqual(self.ficha_video(vid)[campo], valor)
        code, _, _ = self.run_cli("video-editar", vid[:8], "--evento", eid[:8])
        self.assertEqual(code, 0)
        self.assertEqual(self.ficha_video(vid)["evento_id"], eid)
        historial = self.ficha_video(vid)["historial"]
        self.assertEqual(len(historial), len(casos) + 1)
        self.assertIn("editado: descripcion", historial[0])

    def test_no_reabre_la_aptitud(self):
        vid = self.video()
        self.run_cli("video-editar", vid, "--descripcion", "Otra descripción")
        d = self.ficha_video(vid)
        self.assertEqual(d["aptitud"], "firmada")
        self.assertEqual(d["aptitud_por"], "Marta")

    def test_video_atributo_sigue_reabriendo_la_aptitud(self):
        vid = self.video()
        self.run_cli("video-editar", vid, "--descripcion", "Otra descripción")
        code, out, _ = self.run_cli("video-atributo", vid, "--attr", "musica=adaptacion")
        self.assertEqual(code, 0)
        self.assertIn("firmarla de nuevo", out)
        self.assertEqual(self.ficha_video(vid)["aptitud"], "pendiente")

    def test_sin_campos_da_error(self):
        vid = self.video()
        antes = self.ficha_video(vid)
        code, _, err = self.run_cli("video-editar", vid)
        self.assertEqual(code, 2)
        self.assertIn("ningún campo", err)
        self.assertEqual(self.ficha_video(vid), antes)

    def test_id_inexistente(self):
        self.video()
        code, out, err = self.run_cli("video-editar", "ffffffff", "--descripcion", "X")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertTrue(err)
