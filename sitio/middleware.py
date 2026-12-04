"""
Partes apagadas: si en "Datos del sitio" se apaga El Prepa o Campeonatos, sus páginas no
existen (404) para nadie, ni siquiera para el personal. Los datos quedan guardados y el panel
los sigue mostrando, así se puede preparar todo antes de volver a prenderla.

Campeonatos incluye, además de sus páginas públicas, la parte de pilotos del portal: perfil,
autos de carrera, archivos, invitaciones, campeonatos y moderación. Lo de clientes del taller
(órdenes, turnos) sigue andando.
"""
from __future__ import annotations

from django.http import Http404

from . import partes

_RUTAS = (
    ("/prepa/", partes.PREPA),
    ("/campeonatos/", partes.CAMPEONATOS),
    ("/pilotos/", partes.CAMPEONATOS),
    ("/autos/", partes.CAMPEONATOS),
    ("/asociaciones/", partes.CAMPEONATOS),
    ("/portal/campeonatos/", partes.CAMPEONATOS),
    ("/portal/moderacion/", partes.CAMPEONATOS),
    ("/portal/perfil/", partes.CAMPEONATOS),
    ("/portal/autos/", partes.CAMPEONATOS),
    ("/portal/archivos/", partes.CAMPEONATOS),
    ("/portal/invitaciones/", partes.CAMPEONATOS),
    ("/archivos/pilotos/", partes.CAMPEONATOS),
)


def parte_de_la_ruta(ruta: str) -> str | None:
    """La parte que se puede apagar a la que pertenece la dirección (None: ninguna)."""
    for prefijo, clave in _RUTAS:
        if ruta.startswith(prefijo):
            return clave
    return None


class PartesApagadasMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        clave = parte_de_la_ruta(request.path_info)
        # Sólo consulta la base en las direcciones de una parte que se puede apagar.
        if clave and clave not in partes.activas(request):
            raise Http404("Esta parte del sitio no está disponible.")
        return self.get_response(request)
