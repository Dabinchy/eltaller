"""Datos del sitio (/panel/sitio/datos/): contacto, horarios y redes de la web, y partes que se muestran."""
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings

from core.models import Empresa, Usuario

URL = "/panel/sitio/datos/"


def datos(**kw):
    d = {"nombre": "El Taller", "descripcion_web": "Mecánica de confianza en Bariloche.",
         "whatsapp": "294 455-1234", "telefono": "0294 4551234", "email_contacto": "hola@example.com",
         "horarios": "Lunes a viernes de 8 a 18\nSábados de 9 a 13", "direccion": "Av. Siempreviva 742",
         "localidad": "Bariloche", "provincia": "Río Negro", "codigo_postal": "8400", "mapa_url": "",
         "instagram": "@eltaller", "facebook": "", "youtube": "",
         "mostrar_prepa": "on", "mostrar_campeonatos": "on"}
    d.update(kw)
    return {k: v for k, v in d.items() if v is not None}


@override_settings(ALLOWED_HOSTS=["testserver"])
class DatosSitioTests(TestCase):
    def setUp(self):
        self.gerente = self.personal("gerente", "gerente")
        self.adm = self.personal("adm", "administracion")

    def personal(self, nombre, grupo):
        u = Usuario.objects.create_user(nombre, password="x")
        u.groups.add(Group.objects.get(name=grupo))
        return u

    def test_quien_entra(self):
        for grupo in ("mecanico", "jefe"):
            self.client.force_login(self.personal(grupo, grupo))
            self.assertEqual(self.client.get(URL).status_code, 403, grupo)
        portal = Usuario.objects.create_user("cli", password="x", tipo=Usuario.Tipo.PORTAL)
        self.client.force_login(portal)
        self.assertNotEqual(self.client.get(URL).status_code, 200)
        # Gerencia ve las partes; administración, sólo los datos
        self.client.force_login(self.gerente)
        r = self.client.get(URL)
        self.assertContains(r, 'name="mostrar_campeonatos"')
        self.assertContains(self.client.get("/panel/sitio/"), URL)
        self.client.force_login(self.adm)
        r = self.client.get(URL)
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'name="mostrar_campeonatos"')

    def test_crea_la_empresa_y_se_ve_en_la_web(self):
        self.assertFalse(Empresa.objects.exists())
        self.client.force_login(self.gerente)
        r = self.client.post(URL, datos())
        self.assertRedirects(r, URL)
        emp = Empresa.objects.get()
        self.assertEqual(emp.instagram, "eltaller")   # se normaliza
        self.client.logout()
        r = self.client.get("/contacto/")
        self.assertContains(r, "Av. Siempreviva 742")
        self.assertContains(r, "Sábados de 9 a 13")
        self.assertContains(r, "https://www.instagram.com/eltaller/")
        self.assertContains(r, "https://wa.me/5492944551234")   # el número local pasa a formato WhatsApp
        self.assertContains(self.client.get("/"), "Mecánica de confianza en Bariloche.")

    def test_edita_la_que_hay_y_valida_los_links(self):
        Empresa.objects.create(nombre="Viejo nombre")
        self.client.force_login(self.adm)
        r = self.client.post(URL, datos(facebook="https://example.com/taller"))
        self.assertContains(r, "Ese link no es de Facebook.")
        self.assertEqual(Empresa.objects.get().nombre, "Viejo nombre")
        self.client.post(URL, datos(nombre="Nuevo nombre"))
        self.assertEqual(Empresa.objects.get().nombre, "Nuevo nombre")
        self.assertEqual(Empresa.objects.count(), 1)

    def test_administracion_no_apaga_partes(self):
        Empresa.objects.create(nombre="El Taller")
        self.client.force_login(self.adm)
        self.client.post(URL, datos(mostrar_campeonatos=None))   # casilla destildada: se ignora
        self.assertTrue(Empresa.objects.get().mostrar_campeonatos)

    def test_gerencia_apaga_campeonatos(self):
        Empresa.objects.create(nombre="El Taller")
        self.client.force_login(self.gerente)
        self.client.post(URL, datos(mostrar_campeonatos=None))
        emp = Empresa.objects.get()
        self.assertFalse(emp.mostrar_campeonatos)
        self.assertTrue(emp.mostrar_prepa)
        self.assertEqual(self.client.get("/campeonatos/").status_code, 404)
        r = self.client.get("/panel/sitio/")
        self.assertContains(r, "Campeonatos está apagada")
        r = self.client.get("/panel/sitio/portadas/")
        self.assertContains(r, "Apagada")
        # El panel sigue permitiendo cargar contenido de esa parte
        self.assertEqual(self.client.get("/panel/sitio/novedades/nueva/?parte=campeonatos").status_code, 200)
