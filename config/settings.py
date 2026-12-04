"""Configuracion de Django para Cambell."""
import os
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _bool(valor, defecto=False):
    if valor is None:
        return defecto
    return str(valor).strip().lower() in ("1", "true", "yes", "si", "on")


def _ruta(valor):
    """Convierte una ruta de `.env` en absoluta, relativa a la raíz del proyecto."""
    if not valor:
        return ""
    ruta = Path(valor).expanduser()
    return str(ruta if ruta.is_absolute() else BASE_DIR / ruta)


# --- Seguridad ---------------------------------------------------------------
DEBUG = _bool(os.getenv("DEBUG"), False)
SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        # Solo para desarrollo local. En produccion SECRET_KEY es obligatoria.
        SECRET_KEY = "dev-solo-desarrollo-no-usar-en-produccion"
    else:
        raise RuntimeError("Define SECRET_KEY en el archivo .env")

ALLOWED_HOSTS = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

# --- Aplicaciones ------------------------------------------------------------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    # Inicio de sesión con Google (OAuth 2.0)
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    # Cambell
    "usuarios",
    "solicitudes",
    "pagos",
    "mensajeria",
    "anuncios",
    "seguridad",
    "tareas",
    "recomendacion",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Evita que el navegador guarde páginas de usuarios autenticados.
    "usuarios.middleware.SinCacheAutenticadoMiddleware",
    # Si la contrasena no cumple la politica, obliga a cambiarla antes de seguir.
    "usuarios.middleware.ForzarCambioPasswordMiddleware",
    # Las cuentas de Google incompletas completan sus datos antes de usar el sitio.
    "usuarios.middleware.CompletarRegistroMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "usuarios.contexto.navegacion",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# --- Base de datos -----------------------------------------------------------
if os.getenv("DB_ENGINE", "sqlite").lower() == "mysql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.getenv("DB_NAME", "cambell"),
            "USER": os.getenv("DB_USER", "root"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "127.0.0.1"),
            "PORT": os.getenv("DB_PORT", "3306"),
            "OPTIONS": {"charset": "utf8mb4"},
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Transporte seguro -------------------------------------------------------
# Con DEBUG=False se activan HTTPS obligatorio, cookies solo por HTTPS y HSTS.
# Se pueden ajustar por variables de entorno si el proxy ya hace la redirección.
SECURE_SSL_REDIRECT = _bool(os.getenv("SECURE_SSL_REDIRECT"), not DEBUG)
SESSION_COOKIE_SECURE = _bool(os.getenv("SESSION_COOKIE_SECURE"), not DEBUG)
CSRF_COOKIE_SECURE = _bool(os.getenv("CSRF_COOKIE_SECURE"), not DEBUG)
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0" if DEBUG else "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = _bool(
    os.getenv("SECURE_HSTS_INCLUDE_SUBDOMAINS"), not DEBUG
)
SECURE_HSTS_PRELOAD = _bool(os.getenv("SECURE_HSTS_PRELOAD"), not DEBUG)
SECURE_CONTENT_TYPE_NOSNIFF = True
# OpenStreetMap exige un Referer o User-Agent válido en cada tile. El navegador
# no puede cambiar el User-Agent, así que enviamos solo el origen (sin ruta ni
# datos del usuario) a los dominios externos. Con "same-origin" los tiles
# llegaban sin identificación y el proveedor respondía 403.
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# Si hay un proxy inverso que termina el HTTPS, hay que confiar en su cabecera
# (solo se activa explícitamente, para no aceptar cabeceras de cualquiera).
if _bool(os.getenv("TRUST_PROXY_SSL_HEADER"), False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Autenticacion -----------------------------------------------------------
AUTH_USER_MODEL = "usuarios.Usuario"
LOGIN_URL = "usuarios:login"
LOGIN_REDIRECT_URL = "usuarios:panel"
LOGOUT_REDIRECT_URL = "usuarios:login"

# --- Inicio de sesión con Google (django-allauth) ---------------------------
# Las claves se leen del .env. Si falta alguna, el botón de Google no se
# muestra en login ni en registro, pero el resto de la aplicación sigue igual.
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")

SITE_ID = int(os.getenv("SITE_ID", "1"))

AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]

# El modelo Usuario usa `correo`, no `email` ni `username`.
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_USER_MODEL_EMAIL_FIELD = "correo"
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*"]
ACCOUNT_EMAIL_VERIFICATION = "none"
ACCOUNT_ADAPTER = "usuarios.adaptadores.AdaptadorCuenta"

# El correo lo verifica Google. Nunca se pide contraseña para una cuenta social
# y el usuario nuevo elige su rol en una pantalla propia.
SOCIALACCOUNT_AUTO_SIGNUP = False
SOCIALACCOUNT_EMAIL_REQUIRED = True
SOCIALACCOUNT_EMAIL_VERIFICATION = "none"
SOCIALACCOUNT_LOGIN_ON_GET = False
SOCIALACCOUNT_ADAPTER = "usuarios.adaptadores.AdaptadorSocial"
SOCIALACCOUNT_FORMS = {"signup": "usuarios.forms.SocialSignupForm"}
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "APP": {
            "client_id": GOOGLE_CLIENT_ID,
            "secret": GOOGLE_CLIENT_SECRET,
            "key": "",
        },
        "SCOPE": ["profile", "email"],
        "AUTH_PARAMS": {"access_type": "online"},
    }
}

# La contrasena se valida con reglas propias en el formulario de registro
# (8-64 caracteres, mayuscula, minuscula y numero), igual que en la version Java.
# Reglas de Django que complementan la política de `usuarios/politicas.py`.
# La política propia exige mayúscula, minúscula y número; estas validan además
# longitud mínima, contraseñas comunes y contraseñas solo numéricas.
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# --- Internacionalizacion ----------------------------------------------------
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# --- Archivos estaticos y subidos -------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# Destino de `collectstatic` en producción (ya está en .gitignore).
STATIC_ROOT = BASE_DIR / "staticfiles"

# Documentos y selfies de los trabajadores. A diferencia de la version Java
# (donde /uploads/** era publico), aqui NO se sirven por URL publica.
MEDIA_ROOT = BASE_DIR / "uploads"
MEDIA_URL = "/uploads/"
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

# --- Correo ------------------------------------------------------------------
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = "smtp.gmail.com"
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    DEFAULT_FROM_EMAIL = "no-reply@cambell.local"

# --- Reglas de negocio (se usan en fases siguientes) -------------------------
COMISION_PLATAFORMA = 0.03  # 3 % por servicio
UMBRAL_VERIFICACION_FACIAL = 75
# Suscripción premium (pago simulado). Con probabilidad 1.0 siempre se aprueba.
COSTO_SUSCRIPCION_MENSUAL = Decimal(os.getenv("COSTO_SUSCRIPCION_MENSUAL", "19900"))
PROBABILIDAD_PAGO_APROBADO = float(os.getenv("PROBABILIDAD_PAGO_APROBADO", "1.0"))

# --- Verificación facial (patrón Strategy) -----------------------------------
# Con credenciales se usa Face++; sin ellas se usa la estrategia manual y el
# intento queda para revisión de un administrador. Así el proyecto funciona
# aunque no se configure ningún servicio externo.
FACEPP_API_KEY = os.getenv("FACEPP_API_KEY", "")
FACEPP_API_SECRET = os.getenv("FACEPP_API_SECRET", "")
FACEPP_API_URL = os.getenv(
    "FACEPP_API_URL", "https://api-us.faceplusplus.com/facepp/v3/compare"
)

# --- Motor de recomendación (Fase 2) -----------------------------------------
# Cada criterio aporta un peso; la suma debe ser 100 para que el puntaje quede
# en una escala de 0 a 100 fácil de leer en pantalla.
RECOMENDACION_PESOS = {
    "categoria": float(os.getenv("PESO_CATEGORIA", "30")),
    "distancia": float(os.getenv("PESO_DISTANCIA", "25")),
    "calificacion": float(os.getenv("PESO_CALIFICACION", "20")),
    "experiencia": float(os.getenv("PESO_EXPERIENCIA", "10")),
    "disponibilidad": float(os.getenv("PESO_DISPONIBILIDAD", "10")),
    "premium": float(os.getenv("PESO_PREMIUM", "5")),
}
RECOMENDACION_TOP = int(os.getenv("RECOMENDACION_TOP", "3"))
# Actualizaciones manuales del ranking permitidas por minuto y por usuario.
RECOMENDACION_REGENERACIONES_POR_MINUTO = int(
    os.getenv("RECOMENDACION_REGENERACIONES_POR_MINUTO", "5")
)
RECOMENDACION_RUTA_MODELO = Path(
    os.getenv("RECOMENDACION_RUTA_MODELO", BASE_DIR / "recomendacion" / "modelos" / "clasificador.joblib")
)

# --- Consulta de antecedentes (opcional) -------------------------------------
# Sin URL configurada no se llama a ningún servicio externo: se registra que la
# consulta quedó pendiente para revisión manual.
ANTECEDENTES_API_URL = os.getenv("ANTECEDENTES_API_URL", "")
ANTECEDENTES_TIEMPO_LIMITE_MS = int(os.getenv("ANTECEDENTES_TIEMPO_LIMITE_MS", "5000"))

# --- Cifrado de archivos (AES-GCM) -------------------------------------------
# La clave se deriva con SHA-256, igual que CifradoArchivosService.java. Si no
# se define en .env se usa SECRET_KEY para que el proyecto funcione en local.
CLAVE_CIFRADO = os.getenv("CLAVE_CIFRADO", "") or SECRET_KEY

# --- Notificaciones push (FCM, opcional) -------------------------------------
# Deshabilitadas por defecto: sin credenciales de Firebase no se llama a ningún
# servicio externo y la bandeja de notificaciones sigue funcionando normal.
FCM_HABILITADO = _bool(os.getenv("FCM_HABILITADO"), False)
FCM_CREDENCIALES = _ruta(os.getenv("FCM_CREDENCIALES", ""))
FCM_VAPID_PUBLIC_KEY = os.getenv("FCM_VAPID_PUBLIC_KEY", "")
# Dispositivos (tokens) que puede registrar una misma cuenta.
MAX_TOKENS_PUSH_POR_USUARIO = int(os.getenv("MAX_TOKENS_PUSH_POR_USUARIO", "10"))

# Configuración pública de la app Web de Firebase. No es secreta: la usa el
# navegador para obtener el token del dispositivo. El backend usa el JSON de la
# cuenta de servicio (FCM_CREDENCIALES).
FIREBASE_WEB_CONFIG = {
    "apiKey": os.getenv("FIREBASE_API_KEY", ""),
    "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN", ""),
    "projectId": os.getenv("FIREBASE_PROJECT_ID", ""),
    "storageBucket": os.getenv("FIREBASE_STORAGE_BUCKET", ""),
    "messagingSenderId": os.getenv("FIREBASE_MESSAGING_SENDER_ID", ""),
    "appId": os.getenv("FIREBASE_APP_ID", ""),
}

# --- Tareas programadas (equivale a TareasProgramadasService.java) -----------
# Se ejecutan con: python manage.py tareas_programadas
HORAS_REASIGNACION = int(os.getenv("HORAS_REASIGNACION", "1"))
HORAS_SOLICITUD_NO_ATENDIDA = int(os.getenv("HORAS_SOLICITUD_NO_ATENDIDA", "24"))
UMBRAL_REPORTES_SUSPENSION = int(os.getenv("UMBRAL_REPORTES_SUSPENSION", "3"))
DIAS_AVISO_DOCUMENTO = int(os.getenv("DIAS_AVISO_DOCUMENTO", "30"))
DIAS_RECORDATORIO_CALIFICACION = int(os.getenv("DIAS_RECORDATORIO_CALIFICACION", "2"))
DIAS_AVISO_SUSCRIPCION = int(os.getenv("DIAS_AVISO_SUSCRIPCION", "7"))
DIAS_RETENCION_ARCHIVOS = int(os.getenv("DIAS_RETENCION_ARCHIVOS", "365"))

# --- Seguridad de las cuentas ------------------------------------------------
# Intentos fallidos antes de bloquear temporalmente la cuenta y minutos del bloqueo.
MAX_INTENTOS_FALLIDOS = int(os.getenv("MAX_INTENTOS_FALLIDOS", "5"))
MINUTOS_BLOQUEO = int(os.getenv("MINUTOS_BLOQUEO", "15"))
# Horas de vigencia del enlace para restablecer la contrasena.
HORAS_TOKEN_RECUPERACION = int(os.getenv("HORAS_TOKEN_RECUPERACION", "1"))
# Solicitudes de recuperacion permitidas por conexion en una hora.
RECUPERACIONES_PASSWORD_POR_HORA = int(
    os.getenv("RECUPERACIONES_PASSWORD_POR_HORA", "5")
)
# Exportaciones (CSV/Excel/PDF) permitidas por minuto y por usuario.
EXPORTACIONES_POR_MINUTO = int(os.getenv("EXPORTACIONES_POR_MINUTO", "10"))
# Tope de filas que puede llevar un reporte exportado.
MAX_FILAS_EXPORTACION = int(os.getenv("MAX_FILAS_EXPORTACION", "5000"))
# Intentos fallidos permitidos desde una misma conexión (IP) antes de frenar.
MAX_INTENTOS_LOGIN_IP = int(os.getenv("MAX_INTENTOS_LOGIN_IP", "20"))
MINUTOS_BLOQUEO_LOGIN_IP = int(os.getenv("MINUTOS_BLOQUEO_LOGIN_IP", "15"))
