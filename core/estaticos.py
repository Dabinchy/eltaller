"""
Archivos estáticos en producción: cada CSS, JS e imagen se publica con un código según su
contenido (comun.3f9a1c.css). Cuando un archivo cambia, cambia su nombre y el navegador (y
Cloudflare) bajan el nuevo; mientras no cambia, se puede guardar en caché todo el tiempo.

Sin esto, después de actualizar el servidor se mezclaban páginas nuevas con CSS viejo guardado
en caché (por ejemplo, se veían los dos logos de El Taller, el del modo claro y el del oscuro).
"""
from django.contrib.staticfiles.storage import ManifestStaticFilesStorage


class EstaticosConVersion(ManifestStaticFilesStorage):
    # Si una plantilla nombra un archivo que no está, se usa el nombre sin código en lugar de
    # romper la página.
    manifest_strict = False

    # Bootstrap trae comentarios "sourceMappingURL" que apuntan a archivos .map que no se
    # incluyen (sólo sirven para depurar): no se siguen, si no collectstatic falla.
    patterns = tuple(
        (extension, tuple(p for p in reglas if "sourceMappingURL" not in (p if isinstance(p, str) else p[0])))
        for extension, reglas in ManifestStaticFilesStorage.patterns
    )
