from django.contrib import admin

from .models import Calificacion, PrecioCategoria, Solicitud


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    list_display = ("id", "categoria", "estado", "cliente", "trabajador", "urgencia", "fecha_creacion")
    list_filter = ("estado", "categoria", "urgencia")
    search_fields = ("descripcion", "cliente__nombre", "trabajador__nombre")


@admin.register(PrecioCategoria)
class PrecioCategoriaAdmin(admin.ModelAdmin):
    """El administrador ajusta mínimos y rangos sin cambiar código (HU-A12)."""

    list_display = (
        "categoria", "precio_minimo", "sugerido_desde", "sugerido_hasta", "activo", "actualizado"
    )
    list_editable = ("precio_minimo", "sugerido_desde", "sugerido_hasta", "activo")
    list_filter = ("activo", "categoria")
    ordering = ("categoria",)


admin.site.register(Calificacion)
