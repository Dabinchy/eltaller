"""Comando cargar_trabajos: carga trabajos con portada y galería desde un JSON y sus fotos."""
import json
import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from PIL import Image

from .models import FotoTrabajo, Trabajo

MEDIA = tempfile.mkdtemp(prefix="media_cargar_trabajos_test_")
CONTENIDO_REAL = Path(settings.BASE_DIR) / "sitio" / "contenido" / "trabajos_2026_12" / "trabajos.json"


@override_settings(MEDIA_ROOT=MEDIA, ALLOWED_HOSTS=["testserver"])
class CargarTrabajosTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.carpeta = Path(tempfile.mkdtemp(prefix="trabajos_json_"))
        self.addCleanup(shutil.rmtree, self.carpeta, True)
        for nombre in ("portada.jpg", "despues.jpg"):
            Image.new("RGB", (2400, 1800), "gray").save(self.carpeta / nombre, format="JPEG")

    def json(self, **cambios) -> str:
        item = {
            "tipo": "calle", "titulo": "Cambio de radiador", "auto": "Kia 2500",
            "resumen": "Radiador nuevo.", "descripcion": "Texto.", "fecha": "2026-12-09",
            "portada": "portada.jpg",
            "fotos": [{"archivo": "despues.jpg", "etapa": "despues", "epigrafe": "Colocado."}],
        }
        item.update(cambios)
        ruta = self.carpeta / "trabajos.json"
        ruta.write_text(json.dumps({"trabajos": [item]}), encoding="utf-8")
        return str(ruta)

    def correr(self, *args) -> str:
        salida = StringIO()
        call_command("cargar_trabajos", *args, stdout=salida)
        return salida.getvalue()

    def test_carga_publicado_con_portada_y_galeria(self):
        salida = self.correr(self.json())
        t = Trabajo.objects.get()
        self.assertTrue(t.publicado)
        self.assertEqual(t.auto, "Kia 2500")
        self.assertEqual(str(t.fecha), "2026-12-09")
        self.assertTrue(t.portada and t.portada_miniatura)
        with Image.open(t.portada.path) as img:
            self.assertLessEqual(max(img.size), 2000)  # pasó por el procesamiento de fotos
        foto = t.fotos.get()
        self.assertEqual((foto.etapa, foto.epigrafe, foto.orden), ("despues", "Colocado.", 1))
        self.assertIn(f"/trabajos/{t.slug}/", salida)
        # se ve en la web
        self.assertEqual(self.client.get(f"/trabajos/{t.slug}/").status_code, 200)

    def test_borrador_no_se_publica(self):
        self.correr(self.json(), "--borrador")
        self.assertFalse(Trabajo.objects.get().publicado)

    def test_trabajo_marcado_sin_publicar(self):
        self.correr(self.json(publicado=False, portada="", fotos=[]))
        t = Trabajo.objects.get()
        self.assertFalse(t.publicado)
        self.assertFalse(t.portada)

    def test_no_duplica_y_reemplaza_si_se_pide(self):
        ruta = self.json()
        self.correr(ruta)
        self.assertIn("lo salteo", self.correr(ruta))
        self.assertEqual(Trabajo.objects.count(), 1)

        self.correr(self.json(resumen="Otro resumen."), "--reemplazar")
        t = Trabajo.objects.get()
        self.assertEqual(t.resumen, "Otro resumen.")
        self.assertEqual(FotoTrabajo.objects.filter(trabajo=t).count(), 1)

    def test_foto_faltante_avisa_y_no_carga_nada(self):
        with self.assertRaises(CommandError):
            self.correr(self.json(fotos=[{"archivo": "no_existe.jpg"}]))
        self.assertFalse(Trabajo.objects.exists())

    def test_contenido_de_diciembre_carga_entero(self):
        self.correr(str(CONTENIDO_REAL))
        self.assertEqual(Trabajo.objects.count(), 4)
        self.assertEqual(Trabajo.objects.publicados().count(), 4)
        jeep = Trabajo.objects.get(titulo__contains="Jeep")
        self.assertTrue(jeep.publicado and jeep.portada)
        ranger = Trabajo.objects.get(titulo__startswith="Limpieza de DPF")
        self.assertTrue(ranger.portada)  # una sola foto: múltiple y tapa lado a lado
        self.assertEqual(ranger.fotos.count(), 0)
