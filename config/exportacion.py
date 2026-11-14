"""Utilidades compartidas para exportar datos sin inyección de fórmulas.

Excel, LibreOffice y algunas herramientas CSV interpretan como fórmula cualquier
texto que empiece por =, +, - o @. Si ese texto viene de un usuario (por ejemplo
la descripción de una solicitud), al abrir el archivo se puede ejecutar una
fórmula. La defensa estándar es anteponer un apóstrofo a esos textos.
"""
import re

_FORMULA = re.compile(r"^[\s\u00a0]*[=+\-@]")


def texto_seguro(valor):
    """Devuelve el texto listo para una celda de CSV/Excel.

    Solo transforma cadenas; los números, fechas y None se dejan intactos.
    """
    if isinstance(valor, str) and _FORMULA.match(valor):
        return "'" + valor
    return valor
