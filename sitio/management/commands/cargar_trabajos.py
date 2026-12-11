"""
Carga trabajos de El Taller (con portada y galería) desde una carpeta con un trabajos.json y sus fotos.

Uso:
    python manage.py cargar_trabajos sitio/contenido/trabajos_2026_12/trabajos.json
    python manage.py cargar_trabajos <json> --borrador     # quedan sin publicar, para revisarlos en el admin
    python manage.py cargar_trabajos <json> --reemplazar   # pisa los que ya existen con el mismo título

Formato del JSON (las fotos van en la misma carpeta que el JSON):
    {"trabajos": [{
        "tipo": "calle", "titulo": "...", "auto": "...", "resumen": "...", "descripcion": "...",
        "fecha": "2026-12-09", "destacado": false, "publicado": true, "video_url": "",
        "portada": "portada.jpg",
        "fotos": [{"archivo": "foto.jpg", "etapa": "antes|proceso|despues", "epigrafe": "..."}]
    }]}

Las fotos pasan por el mismo procesamiento que las del admin (se achican, se les borran los metadatos
y se genera la miniatura). Si un trabajo ya existe (mismo título y tipo), se saltea salvo --reemplazar.
"publicado": false en un trabajo lo deja sin publicar aunque no se use --borrador (ej.: le falta la foto).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import reverse

from sitio.models import FotoTrabajo, Trabajo

_CAMPOS_TEXTO = ("auto", "resumen", "descripcion", "video_url")


def _archivo(carpeta: Path, nombre: str) -> ContentFile:
    ruta = carpeta / nombre
    if not ruta.is_file():
        raise CommandError(f"No encuentro la foto {ruta}.")
    return ContentFile(ruta.read_bytes(), name=ruta.name)


class Command(BaseCommand):
    help = "Carga trabajos de El Taller (portada + galería) desde un trabajos.json y sus fotos."

    def add_arguments(self, parser):
        parser.add_argument("json", help="Ruta al trabajos.json (las fotos van en la misma carpeta).")
        parser.add_argument("--borrador", action="store_true", help="Cargarlos sin publicar.")
        parser.add_argument("--reemplazar", action="store_true", help="Pisar los que ya existen con el mismo título.")

    def handle(self, *args, **opciones):
        ruta = Path(opciones["json"])
        if not ruta.is_file():
            raise CommandError(f"No encuentro {ruta}.")
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise CommandError(f"{ruta} no es un JSON válido: {e}") from e

        carpeta = ruta.parent
        creados = salteados = 0
        for item in datos.get("trabajos", []):
            titulo = item["titulo"]
            tipo = item.get("tipo", Trabajo.Tipo.CALLE)
            existente = Trabajo.objects.filter(titulo=titulo, tipo=tipo).first()
            if existente and not opciones["reemplazar"]:
                self.stdout.write(f"Ya existe, lo salteo: {titulo}")
                salteados += 1
                continue
            try:
                publicado = bool(item.get("publicado", True)) and not opciones["borrador"]
                trabajo = self._guardar(existente, item, tipo, carpeta, publicado=publicado)
            except ValidationError as e:
                raise CommandError(f"«{titulo}»: {'; '.join(e.messages)}") from e
            estado = "publicado" if trabajo.publicado else "borrador"
            url = reverse("sitio:trabajo", args=[trabajo.slug])
            self.stdout.write(self.style.SUCCESS(
                f"{'Actualizado' if existente else 'Cargado'} ({estado}): {trabajo.titulo} → {url}"
            ))
            creados += 1

        self.stdout.write(self.style.SUCCESS(f"Listo: {creados} cargado(s), {salteados} salteado(s)."))

    @transaction.atomic
    def _guardar(self, trabajo: Trabajo | None, item: dict, tipo: str, carpeta: Path, publicado: bool) -> Trabajo:
        if trabajo is None:
            trabajo = Trabajo(titulo=item["titulo"], tipo=tipo)
        else:
            trabajo.fotos.all().delete()
        for campo in _CAMPOS_TEXTO:
            setattr(trabajo, campo, item.get(campo, ""))
        if item.get("fecha"):
            trabajo.fecha = date.fromisoformat(item["fecha"])
        trabajo.destacado = bool(item.get("destacado", False))
        trabajo.publicado = publicado
        if item.get("portada"):
            trabajo.portada = _archivo(carpeta, item["portada"])
        trabajo.full_clean(exclude=["slug"])
        trabajo.save()

        for orden, foto in enumerate(item.get("fotos", []), start=1):
            f = FotoTrabajo(
                trabajo=trabajo,
                imagen=_archivo(carpeta, foto["archivo"]),
                epigrafe=foto.get("epigrafe", ""),
                etapa=foto.get("etapa", ""),
                orden=orden,
            )
            f.full_clean()
            f.save()
        return trabajo
