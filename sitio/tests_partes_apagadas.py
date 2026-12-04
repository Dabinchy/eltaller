"""
Partes apagadas (Datos del sitio): El Prepa o Campeonatos se pueden apagar. Sus páginas dan 404
para todos, salen de los menús y de las novedades, y con Campeonatos apagado el portal queda
sólo para clientes del taller (sin pilotos, moderación ni registro de pilotos).
"""
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings

from clientes.models import Cliente
from core.models import Empresa, Usuario
from portal import servicios
from portal.models import AccesoCliente, Asociacion, Membresia
from sitio.models import Publicacion


@override_settings(ALLOWED_HOSTS=["testserver"])
class Base(TestCase):
    def setUp(self):
        self.empresa = Empresa.objects.create(nombre="El Taller")
        self.gerente = Usuario.objects.create_user("gerente", password="x", is_staff=True)
        self.gerente.groups.add(Group.objects.get(name="gerente"))

    def apagar(self, **partes):
        for campo, valor in partes.items():
            setattr(self.empresa, f"mostrar_{campo}", valor)
        self.empresa.save()


class CampeonatosApagadoTests(Base):
    def setUp(self):
        super().setUp()
        self.asoc = Asociacion.objects.create(nombre="Pista Norte")
        self.mod = Usuario.objects.create_user("mod", password="x", tipo=Usuario.Tipo.PORTAL)
        servicios.aprobar_membresia(
            Membresia.objects.create(usuario=self.mod, asociacion=self.asoc, rol=Membresia.Rol.MODERADOR), self.gerente)
        self.piloto = Usuario.objects.create_user("piloto", password="x", tipo=Usuario.Tipo.PORTAL)
        servicios.aprobar_membresia(
            Membresia.objects.create(usuario=self.piloto, asociacion=self.asoc, rol=Membresia.Rol.PILOTO), self.gerente)
        servicios.aprobar_acceso(AccesoCliente.objects.create(usuario=self.piloto), self.gerente,
                                 cliente=Cliente.objects.create(nombre="Juan"), rol=AccesoCliente.Rol.TITULAR)
        self.de_campeonatos = Publicacion.objects.create(parte="campeonatos", asociacion=self.asoc, titulo="Fecha 3",
                                                         resumen="x", publicada=True)
        self.del_taller = Publicacion.objects.create(parte="taller", titulo="Service de invierno", resumen="x",
                                                     publicada=True)

    def test_prendido_anda_todo(self):
        for url in ("/campeonatos/", "/pilotos/", "/asociaciones/", f"/asociaciones/{self.asoc.slug}/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)
        self.assertContains(self.client.get("/"), 'href="/campeonatos/"')

    def test_paginas_publicas_dan_404_y_salen_de_los_menus(self):
        self.apagar(campeonatos=False)
        for url in ("/campeonatos/", "/campeonatos/zonal-2026/", "/pilotos/", "/pilotos/juan/", "/autos/falcon/",
                    "/asociaciones/", f"/asociaciones/{self.asoc.slug}/", "/archivos/pilotos/juan/foto/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        # Ni siquiera el personal las ve
        self.client.force_login(self.gerente)
        self.assertEqual(self.client.get("/campeonatos/").status_code, 404)
        for url in ("/", "/prepa/", "/contacto/"):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url)
            self.assertNotContains(r, 'href="/campeonatos/"')
            self.assertContains(r, 'href="/prepa/"')

    def test_novedades_de_campeonatos_no_se_ven(self):
        self.apagar(campeonatos=False)
        r = self.client.get("/publicaciones/")
        self.assertContains(r, "Service de invierno")
        self.assertNotContains(r, "Fecha 3")
        self.assertNotContains(r, "?parte=campeonatos")
        self.assertNotContains(self.client.get("/publicaciones/?parte=campeonatos"), "Fecha 3")
        self.assertEqual(self.client.get(f"/publicaciones/{self.de_campeonatos.slug}/").status_code, 404)
        self.assertEqual(self.client.get(f"/publicaciones/?asociacion={self.asoc.slug}").status_code, 404)

    def test_ingreso_de_pilotos_vuelve_a_el_taller(self):
        self.apagar(campeonatos=False)
        r = self.client.get("/ingresar/?parte=campeonatos")
        self.assertContains(r, "Seguí tu vehículo")
        self.assertNotContains(r, "Acceso pilotos")
        self.assertContains(r, "¿Sos cliente y no tenés cuenta?")

    def test_portal_sin_pilotos_ni_moderacion(self):
        self.apagar(campeonatos=False)
        self.client.force_login(self.mod)
        for url in ("/portal/moderacion/", "/portal/moderacion/novedades/", "/portal/moderacion/campeonatos/",
                    "/portal/campeonatos/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        r = self.client.get("/portal/")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "/portal/moderacion/")
        self.assertNotContains(r, "Moderación")
        # Piloto que además es cliente: le queda lo del taller
        self.client.force_login(self.piloto)
        for url in ("/portal/perfil/", "/portal/autos/", "/portal/archivos/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        r = self.client.get("/portal/")
        self.assertContains(r, "/portal/taller/")
        self.assertNotContains(r, "/portal/perfil/")
        self.assertNotContains(r, "/portal/campeonatos/")
        self.assertEqual(self.client.get("/portal/taller/").status_code, 200)

    def test_registro_solo_de_clientes(self):
        self.apagar(campeonatos=False)
        r = self.client.get("/portal/registro/")
        self.assertNotContains(r, "Soy piloto")
        self.assertNotContains(r, 'name="asociacion"')
        r = self.client.post("/portal/registro/", {
            "nombre": "Ana", "apellido": "Gómez", "dni": "30111222", "email": "ana@example.com",
            "username": "ana", "password": "Clave-Segura-2026", "password2": "Clave-Segura-2026",
            "nota_cliente": "Traje el Gol", "soy_piloto": "on", "asociacion": self.asoc.pk,   # se ignoran
        })
        self.assertRedirects(r, "/portal/", fetch_redirect_response=False)
        ana = Usuario.objects.get(username="ana")
        self.assertTrue(AccesoCliente.objects.filter(usuario=ana, estado=AccesoCliente.Estado.PENDIENTE).exists())
        self.assertFalse(Membresia.objects.filter(usuario=ana).exists())

    def test_se_vuelve_a_prender(self):
        self.apagar(campeonatos=False)
        self.assertEqual(self.client.get("/campeonatos/").status_code, 404)
        self.apagar(campeonatos=True)
        self.assertEqual(self.client.get("/campeonatos/").status_code, 200)
        self.assertContains(self.client.get("/portal/registro/"), "Soy piloto")


class PrepaApagadoTests(Base):
    def test_prepa_da_404_y_sale_de_los_menus(self):
        Publicacion.objects.create(parte="prepa", titulo="Motor nuevo", resumen="x", publicada=True)
        self.apagar(prepa=False)
        for url in ("/prepa/", "/prepa/competicion/", "/prepa/proyectos/", "/prepa/proyectos/falcon/", "/prepa/consulta/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
        r = self.client.get("/")
        self.assertNotContains(r, 'href="/prepa/"')
        self.assertContains(r, 'href="/campeonatos/"')
        self.assertNotContains(self.client.get("/publicaciones/"), "Motor nuevo")
        # El portal de clientes y el ingreso siguen andando
        self.assertEqual(self.client.get("/ingresar/?parte=prepa").status_code, 200)

    def test_las_dos_apagadas(self):
        self.apagar(prepa=False, campeonatos=False)
        r = self.client.get("/")
        self.assertNotContains(r, 'href="/prepa/"')
        self.assertNotContains(r, 'href="/campeonatos/"')
        self.assertNotContains(r, "sitio-banda")
        r = self.client.get("/publicaciones/")
        self.assertContains(r, "Lo último del taller.")
        self.assertNotContains(r, "sitio-pill")


@override_settings(ALLOWED_HOSTS=["testserver"])
class SinEmpresaTests(TestCase):
    def test_sin_datos_cargados_se_ve_todo(self):
        self.assertFalse(Empresa.objects.exists())
        for url in ("/", "/prepa/", "/campeonatos/"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_una_sola_consulta_por_pedido(self):
        from django.test import RequestFactory

        from sitio import partes

        pedido = RequestFactory().get("/")
        with self.assertNumQueries(1):
            self.assertEqual(partes.activas(pedido), {"taller", "prepa", "campeonatos"})
            partes.activas(pedido)
