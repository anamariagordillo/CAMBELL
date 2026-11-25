"""Validación real de archivos subidos (equivale a ValidacionArchivosService.java).

No basta con mirar la extensión ni el `content_type` que declara el navegador:
ambos los controla quien sube el archivo. Aquí se revisa también la firma real
del contenido, que las imágenes se puedan abrir y que no sean desproporcionadas.
"""
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from PIL import Image, UnidentifiedImageError

EXTENSIONES_PERMITIDAS = ["jpg", "jpeg", "png", "webp", "gif", "pdf", "heic", "heif"]
# La foto de perfil es pública dentro de Cambell: solo formatos que todos los
# navegadores pueden mostrar. El resto de archivos (documentos, anuncios) sigue
# usando la lista amplia de arriba.
EXTENSIONES_FOTO = ["jpg", "jpeg", "png", "webp"]
MIMES_PERMITIDOS = {
    "image/jpeg", "image/png", "image/webp", "image/gif",
    "application/pdf", "image/heic", "image/heif",
}
MIMES_FOTO = {"image/jpeg", "image/png", "image/webp"}

TAMANO_MAXIMO = 5 * 1024 * 1024  # 5 MB
MAX_PIXELES = 40_000_000         # ~40 megapíxeles (una foto de celular ronda 12)
MAX_DIMENSION = 12_000           # píxeles por lado

# Pillow avisa (o falla) con imágenes que podrían agotar la memoria al abrirlas.
Image.MAX_IMAGE_PIXELS = MAX_PIXELES

# Validadores de extensión para los campos de archivo de los modelos
validar_extension = FileExtensionValidator(allowed_extensions=EXTENSIONES_PERMITIDAS)
validar_extension_foto = FileExtensionValidator(allowed_extensions=EXTENSIONES_FOTO)

# Marcas de archivo (magic bytes). El tipo se deduce del contenido, no del nombre.
_MARCAS_HEIC = {
    b"heic", b"heix", b"hevc", b"hevx",
    b"mif1", b"msf1", b"heim", b"heis",
}


def _leer_inicio(archivo, cantidad=1024):
    """Lee los primeros bytes sin dejar el puntero movido (Django debe guardarlo después)."""
    posicion = archivo.tell()
    archivo.seek(0)
    datos = archivo.read(cantidad)
    archivo.seek(posicion)
    return datos


def _tipo_por_firma(inicio):
    """Devuelve 'jpg', 'png', 'gif', 'webp', 'pdf' o 'heic'; None si no es válido."""
    if inicio.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if inicio.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if inicio.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if len(inicio) >= 12 and inicio[:4] == b"RIFF" and inicio[8:12] == b"WEBP":
        return "webp"
    if inicio.lstrip().startswith(b"%PDF-"):
        return "pdf"
    if len(inicio) >= 12 and inicio[4:8] == b"ftyp" and inicio[8:12] in _MARCAS_HEIC:
        return "heic"
    return None


def _extension_normalizada(archivo):
    extension = Path(getattr(archivo, "name", "") or "").suffix.lower().lstrip(".")
    if extension == "jpeg":
        return "jpg"
    if extension == "heif":
        return "heic"
    return extension


def _validar_imagen(archivo):
    """Comprueba que la imagen se pueda abrir y que sus dimensiones sean razonables."""
    try:
        archivo.seek(0)
        with Image.open(archivo) as imagen:
            ancho, alto = imagen.size
            # verify() detecta archivos truncados o con cabeceras falsas.
            imagen.verify()
    except Image.DecompressionBombError:
        raise ValidationError("La imagen es demasiado grande para procesarla.")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        raise ValidationError("El archivo no es una imagen válida o está dañado.")
    finally:
        archivo.seek(0)

    if ancho <= 0 or alto <= 0:
        raise ValidationError("La imagen no tiene dimensiones válidas.")
    if ancho * alto > MAX_PIXELES or max(ancho, alto) > MAX_DIMENSION:
        raise ValidationError(
            f"La imagen es demasiado grande (máximo {MAX_DIMENSION} px por lado)."
        )


def validar_mime(archivo, mimes=None):
    """Comprueba también el tipo MIME enviado por el navegador (solo en subidas nuevas)."""
    permitidos = mimes or MIMES_PERMITIDOS
    mime = (getattr(archivo, "content_type", "") or "").lower()
    if mime and mime not in permitidos:
        mensaje = (
            "El tipo de archivo no coincide con un formato permitido (JPG, PNG o WebP)."
            if permitidos is MIMES_FOTO
            else "El tipo de archivo no coincide con un formato permitido (imagen o PDF)."
        )
        raise ValidationError(mensaje)
    return archivo


def validar_archivo(
    archivo, tamano_maximo=TAMANO_MAXIMO, extensiones=None, mimes=None
):
    """Valida extensión, MIME declarado, tamaño, contenido real y dimensiones.

    Lanza `ValidationError` con un mensaje listo para mostrarle a la persona.
    Con `extensiones=EXTENSIONES_FOTO` solo se aceptan JPG, PNG y WebP.
    """
    if archivo is None:
        raise ValidationError("Debes seleccionar un archivo.")

    if getattr(archivo, "size", 0) > tamano_maximo:
        megas = tamano_maximo // (1024 * 1024)
        raise ValidationError(f"El archivo no puede superar los {megas} MB.")

    extensiones = list(extensiones or EXTENSIONES_PERMITIDAS)
    FileExtensionValidator(allowed_extensions=extensiones)(archivo)
    validar_mime(archivo, mimes)

    tipo = _tipo_por_firma(_leer_inicio(archivo))
    if tipo is None:
        raise ValidationError("El contenido del archivo no es una imagen o un PDF válido.")

    if tipo != _extension_normalizada(archivo):
        raise ValidationError("El contenido del archivo no coincide con su extensión.")

    if tipo not in extensiones:
        raise ValidationError("Solo se permiten fotos JPG, PNG o WebP.")

    # HEIC/HEIF no se decodifican con Pillow sin un complemento adicional; al
    # menos se comprueba su firma real. El resto de imágenes se abren y miden.
    if tipo in {"jpg", "png", "gif", "webp"}:
        _validar_imagen(archivo)

    return archivo


def validar_foto_perfil(archivo, tamano_maximo=TAMANO_MAXIMO):
    """Foto de perfil: JPG, PNG o WebP, con el mismo límite de tamaño."""
    return validar_archivo(
        archivo,
        tamano_maximo=tamano_maximo,
        extensiones=EXTENSIONES_FOTO,
        mimes=MIMES_FOTO,
    )
