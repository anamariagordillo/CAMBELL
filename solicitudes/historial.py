"""Filtros y exportación PDF de los historiales de cliente y trabajador.

Se reutiliza ReportLab (ya instalado para los reportes de ingresos) y las
mismas utilidades de escape XML para que ningún texto del usuario pueda
inyectar marcas en el documento.
"""
import io
import logging
from datetime import date
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import redirect
from django.utils import timezone
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config.exportacion import escapar_xml
from config.limites import permitir

from .models import EstadoSolicitud

logger = logging.getLogger(__name__)

MARCA = "Cambell"
SLOGAN = "Conectamos el talento de tu barrio, con seguridad"
NARANJA = colors.HexColor("#FF6B00")
ESTADOS_EXPORTABLES = [
    estado for estado in EstadoSolicitud.values if estado != EstadoSolicitud.PENDIENTE
]
OPCIONES_ESTADO = [
    (estado, dict(EstadoSolicitud.choices)[estado]) for estado in ESTADOS_EXPORTABLES
]


def _fecha(valor):
    try:
        return date.fromisoformat((valor or "").strip())
    except (TypeError, ValueError):
        return None


def leer_filtros(request):
    """Lee estado y rango de fechas sin dejar entrar valores arbitrarios."""
    estado = (request.GET.get("estado") or "").upper()
    if estado not in ESTADOS_EXPORTABLES:
        estado = ""
    desde = _fecha(request.GET.get("desde"))
    hasta = _fecha(request.GET.get("hasta"))
    if desde and hasta and desde > hasta:
        desde = hasta = None
    datos = {}
    if estado:
        datos["estado"] = estado
    if desde:
        datos["desde"] = desde.isoformat()
    if hasta:
        datos["hasta"] = hasta.isoformat()
    return {
        "estado": estado,
        "desde": desde,
        "hasta": hasta,
        "fecha_desde": desde,
        "fecha_hasta": hasta,
        "consulta": urlencode(datos),
    }


def filtrar(queryset, filtros):
    """Aplica los filtros leídos del querystring a una consulta de solicitudes."""
    if filtros["estado"]:
        queryset = queryset.filter(estado=filtros["estado"])
    if filtros["desde"]:
        queryset = queryset.filter(fecha_creacion__date__gte=filtros["desde"])
    if filtros["hasta"]:
        queryset = queryset.filter(fecha_creacion__date__lte=filtros["hasta"])
    return queryset


def _maximo_filas():
    return int(getattr(settings, "MAX_FILAS_EXPORTACION", 5000))


def _fecha_corta(valor):
    return timezone.localtime(valor).strftime("%d/%m/%Y") if valor else "-"


def _dinero(valor):
    return f"${valor:,.0f}" if valor is not None else "-"


def _cortar(texto, limite=90):
    texto = (texto or "").strip()
    return texto if len(texto) <= limite else texto[: limite - 1] + "…"


def _periodo(filtros):
    if filtros["desde"] and filtros["hasta"]:
        return f"{filtros['desde'].strftime('%d/%m/%Y')} a {filtros['hasta'].strftime('%d/%m/%Y')}"
    if filtros["desde"]:
        return f"desde {filtros['desde'].strftime('%d/%m/%Y')}"
    if filtros["hasta"]:
        return f"hasta {filtros['hasta'].strftime('%d/%m/%Y')}"
    return "Todo el historial"


def _columnas(para_trabajador):
    if para_trabajador:
        return (
            ["Creado", "Cerrado", "Servicio", "Cliente", "Localidad", "Estado", "Calif.", "Precio"],
            [10, 10, 25, 14, 13, 12, 7, 9],
        )
    return (
        ["Creado", "Cerrado", "Servicio", "Categoría", "Zona", "Trabajador", "Estado", "Calif.", "Precio"],
        [9, 9, 22, 12, 15, 13, 10, 5, 5],
    )


def _fila(solicitud, para_trabajador):
    comun = [
        _fecha_corta(solicitud.fecha_creacion),
        _fecha_corta(solicitud.fecha_finalizacion),
        _cortar(solicitud.descripcion),
    ]
    if para_trabajador:
        return comun + [
            _cortar(solicitud.cliente.nombre if solicitud.cliente_id else "-", 40),
            _cortar(solicitud.localidad or solicitud.zona, 30),
            solicitud.get_estado_display(),
            f"{solicitud.calificacion}/5" if solicitud.calificacion else "-",
            _dinero(solicitud.precio_ofertado),
        ]
    return comun + [
        solicitud.get_categoria_display(),
        _cortar(solicitud.zona, 40),
        _cortar(solicitud.trabajador.nombre if solicitud.trabajador_id else "-", 30),
        solicitud.get_estado_display(),
        f"{solicitud.calificacion}/5" if solicitud.calificacion else "-",
        _dinero(solicitud.precio_ofertado),
    ]


def construir_logo():
    """Logo vectorial de Cambell: cuadro naranja con la “C” y el nombre al lado.

    Se dibuja con ReportLab para no depender de archivos de imagen ni de
    servicios externos; el PDF queda igual en cualquier entorno.
    """
    marca = Drawing(34, 34)
    marca.add(Rect(0, 0, 34, 34, rx=7, ry=7, fillColor=NARANJA, strokeColor=None))
    marca.add(String(
        17, 9, "C", fontName="Helvetica-Bold", fontSize=22,
        fillColor=colors.white, textAnchor="middle",
    ))
    estilo_nombre = ParagraphStyle(
        "logo-nombre", fontName="Helvetica-Bold", fontSize=22,
        textColor=NARANJA, leading=26,
    )
    estilo_slogan = ParagraphStyle(
        "logo-slogan", fontName="Helvetica-Oblique", fontSize=9,
        textColor=colors.HexColor("#6B6B6B"), leading=12,
    )
    return Table(
        [[marca, Paragraph(MARCA, estilo_nombre)],
         ["", Paragraph(SLOGAN, estilo_slogan)]],
        colWidths=[34, 250],
        rowHeights=[34, 14],
    )


def generar_pdf(solicitudes, titulo, filtros, usuario, para_trabajador=False):
    """Devuelve el PDF en bytes con el historial ya filtrado."""
    registros = list(solicitudes)
    total = len(registros)
    visibles = registros[: _maximo_filas()]
    salida = io.BytesIO()
    pagina = landscape(A4)
    documento = SimpleDocTemplate(
        salida, pagesize=pagina, leftMargin=36, rightMargin=36, topMargin=38, bottomMargin=38,
        title=titulo,
    )
    ancho_util = pagina[0] - 72
    gris = colors.HexColor("#6B6B6B")
    texto = colors.HexColor("#1A1A1A")

    estilo_titulo = ParagraphStyle("titulo", fontName="Helvetica-Bold", fontSize=15, textColor=texto, leading=19)
    estilo_celda = ParagraphStyle("celda", fontName="Helvetica", fontSize=8, textColor=texto, leading=10)
    estilo_encabezado = ParagraphStyle(
        "encabezado", parent=estilo_celda, fontName="Helvetica-Bold", textColor=colors.white
    )
    estilo_pie = ParagraphStyle("pie", fontName="Helvetica", fontSize=8, textColor=gris)

    def celda(valor, estilo=estilo_celda):
        return Paragraph(escapar_xml(str(valor)), estilo)

    elementos = [
        construir_logo(),
        Spacer(1, 10),
        Paragraph(escapar_xml(titulo), estilo_titulo),
        Spacer(1, 6),
    ]
    encabezado = Table(
        [
            [celda("Titular"), celda(usuario.nombre)],
            [celda("Correo"), celda(usuario.correo or "-")],
            [celda("Periodo"), celda(_periodo(filtros))],
            [celda("Generado"), celda(timezone.localtime().strftime("%d/%m/%Y %H:%M"))],
            [celda("Registros"), celda(total)],
        ],
        colWidths=[100, ancho_util - 100],
    )
    encabezado.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    elementos += [encabezado, Spacer(1, 12)]

    columnas, proporciones = _columnas(para_trabajador)
    anchos = [ancho_util * p / sum(proporciones) for p in proporciones]
    datos = [[celda(nombre, estilo_encabezado) for nombre in columnas]]
    for solicitud in visibles:
        datos.append([celda(valor) for valor in _fila(solicitud, para_trabajador)])

    estilos = [
        ("BACKGROUND", (0, 0), (-1, 0), NARANJA),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDDDDD")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for indice in range(1, len(datos)):
        if indice % 2 == 0:
            estilos.append(("BACKGROUND", (0, indice), (-1, indice), colors.HexColor("#FFF6EE")))

    tabla = Table(datos, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle(estilos))
    elementos += [tabla, Spacer(1, 10)]

    if total > len(visibles):
        elementos.append(celda(
            f"Nota: el historial tiene {total} registros; se muestran los {len(visibles)} "
            "más recientes por límite de seguridad.",
            estilo_pie,
        ))
    elementos.append(celda("Documento generado por Cambell - Servicios a domicilio.", estilo_pie))
    documento.build(elementos)
    return salida.getvalue()


def exportar(request, para_trabajador=False):
    """Prepara la descarga con filtro de rol, límite de frecuencia y sin caché."""
    if para_trabajador:
        nombre = "historial_trabajos"
        titulo = "Historial de trabajos"
        destino = "solicitudes:historial_trabajos"
        clave = f"exportacion:historial:trabajador:{request.user.pk}"
    else:
        nombre = "historial_servicios"
        titulo = "Historial de servicios"
        destino = "solicitudes:historial_cliente"
        clave = f"exportacion:historial:cliente:{request.user.pk}"

    if not permitir(clave, settings.EXPORTACIONES_POR_MINUTO):
        messages.error(
            request,
            "Descargaste muchos reportes seguidos. Espera un minuto e inténtalo de nuevo.",
        )
        return redirect(destino)

    filtros = leer_filtros(request)
    if para_trabajador:
        from .consultas import historial_del_trabajador
        consulta = historial_del_trabajador(request.user)
    else:
        from . import servicios
        consulta = servicios.historial_del_cliente(request.user)
    consulta = filtrar(consulta, filtros)

    try:
        contenido = generar_pdf(consulta, titulo, filtros, request.user, para_trabajador)
    except Exception:
        logger.exception("No se pudo generar el PDF del historial")
        messages.error(request, "No se pudo generar el PDF. Inténtalo de nuevo.")
        return redirect(destino)

    respuesta = HttpResponse(contenido, content_type="application/pdf")
    respuesta["Content-Disposition"] = (
        f'attachment; filename="{nombre}_{timezone.localdate().isoformat()}.pdf"'
    )
    respuesta["Cache-Control"] = "private, no-store"
    return respuesta
