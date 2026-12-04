"""Ayudas para las plantillas del sitio público: links de WhatsApp e Instagram."""
from __future__ import annotations

import re
from urllib.parse import quote

from django import template

register = template.Library()


def numero_whatsapp(numero: str) -> str:
    """
    El número como lo pide WhatsApp (sólo dígitos, con código de país). Si no empieza con 54, se
    asume Argentina: "011 2345-6789" o "11 2345 6789" pasan a 5491123456789.
    """
    digitos = re.sub(r"\D", "", numero or "")
    if digitos and not digitos.startswith("54"):
        digitos = digitos.lstrip("0")
        if len(digitos) == 10:
            digitos = "549" + digitos
    return digitos


@register.simple_tag
def whatsapp_url(numero: str, texto: str = "") -> str:
    """Link para abrir un chat de WhatsApp (wa.me)."""
    digitos = numero_whatsapp(numero)
    if not digitos:
        return ""
    url = f"https://wa.me/{digitos}"
    return f"{url}?text={quote(texto)}" if texto else url


@register.filter
def instagram_url(usuario: str) -> str:
    return f"https://www.instagram.com/{usuario}/" if usuario else ""
