from django.db import migrations, models


def borrar_tokens_viejos(apps, schema_editor):
    """Los enlaces emitidos antes de este cambio quedan invalidados.

    Son de vida corta (una hora) y no se puede recuperar el token original a
    partir del hash, así que se descartan para poder cambiar la columna.
    """
    apps.get_model("usuarios", "TokenRecuperacion").objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("usuarios", "0003_archivo_verificacion_horario"),
    ]

    operations = [
        migrations.RunPython(borrar_tokens_viejos, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="tokenrecuperacion",
            name="token",
        ),
        migrations.AddField(
            model_name="tokenrecuperacion",
            name="token_hash",
            field=models.CharField(max_length=64, unique=True),
        ),
    ]
