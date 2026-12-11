"""«Ver como…» en el gestor (cambio ver-como, 11-12-2026): sin red ni base. Ejecutar: python3 -I tests/test_ver_como.py"""
import os, sys, time, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "api"))
os.environ["GESTOR_CLAVE_SUPERADMIN"] = "clave-de-prueba-superadmin"
os.environ["GESTOR_CLAVE_OFICINA"] = "clave-de-prueba-oficina"
import gestor as GS  # noqa: E402
import equipo as EQ  # noqa: E402


class VerComo(unittest.TestCase):
    def setUp(self):
        self.jefe = GS.sesion_de(GS.firmar("superadmin"))
        self.oficina = GS.sesion_de(GS.firmar("oficina"))

    def test_sin_galleta_nada_cambia(self):
        self.assertEqual(GS.como_aplicar(self.jefe, None), self.jefe)

    def test_como_editor_tiene_lo_del_editor_y_su_nombre(self):
        s = GS.como_aplicar(self.jefe, GS.como_firmar("superadmin", "editor"))
        self.assertEqual(s["perfil"], "editor")
        self.assertEqual(s["permisos"], EQ.PERFILES["editor"]["permisos"])
        self.assertNotIn("equipo", s["permisos"])
        self.assertIn("viendo como Editor", s["nombre"])
        self.assertEqual(s["real"]["perfil"], "superadmin")

    def test_nunca_como_superadmin_ni_perfil_raro(self):
        for p in ("superadmin", "conductor"):
            self.assertEqual(GS.como_aplicar(self.jefe, GS.como_firmar("superadmin", p))["perfil"], "superadmin")

    def test_solo_el_editor_jefe(self):
        self.assertEqual(GS.como_aplicar(self.oficina, GS.como_firmar("oficina", "editor"))["perfil"], "oficina")

    def test_atada_a_su_sesion(self):
        self.assertEqual(GS.como_aplicar(self.jefe, GS.como_firmar("p-1-0", "editor"))["perfil"], "superadmin")

    def test_firma_falsa_o_caducada(self):
        v = GS.como_firmar("superadmin", "editor")
        self.assertEqual(GS.como_aplicar(self.jefe, v[:-1] + ("0" if v[-1] != "0" else "1"))["perfil"], "superadmin")
        msg = "como-editor-superadmin.%d" % (int(time.time()) - 5)
        self.assertEqual(GS.como_aplicar(self.jefe, msg + "." + GS._firma(msg))["perfil"], "superadmin")


if __name__ == "__main__":
    unittest.main()
