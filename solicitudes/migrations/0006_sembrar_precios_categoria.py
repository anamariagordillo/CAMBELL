"""Valores iniciales de los precios por categoría.

Los deja en la base de datos para que el administrador pueda cambiarlos desde
`/django-admin/` sin editar código. Si borra una fila, el sistema usa el mínimo
general y deja de mostrar un rango sugerido para esa categoría.
"""
from decimal import Decimal

from django.db import migrations

VALORES = {
    "PLOMERIA": ("15000.00", "50000.00", "150000.00"),
    "ELECTRICIDAD": ("15000.00", "60000.00", "180000.00"),
    "CERRAJERIA": ("15000.00", "30000.00", "90000.00"),
    "ELECTRODOMESTICOS": ("15000.00", "40000.00", "120000.00"),
    "AIRE_ACONDICIONADO": ("25000.00", "120000.00", "350000.00"),
    "CARPINTERIA": ("15000.00", "60000.00", "200000.00"),
}


def sembrar(apps, schema_editor):
    PrecioCategoria = apps.get_model("solicitudes", "PrecioCategoria")
    for categoria, (minimo, desde, hasta) in VALORES.items():
        PrecioCategoria.objects.get_or_create(
            categoria=categoria,
            defaults={
                "precio_minimo": Decimal(minimo),
                "sugerido_desde": Decimal(desde),
                "sugerido_hasta": Decimal(hasta),
                "activo": True,
            },
        )


def limpiar(apps, schema_editor):
    PrecioCategoria = apps.get_model("solicitudes", "PrecioCategoria")
    PrecioCategoria.objects.filter(categoria__in=VALORES).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("solicitudes", "0005_preciocategoria_alter_solicitud_descripcion"),
    ]

    operations = [
        migrations.RunPython(sembrar, limpiar),
    ]
