# Guía de sustentación de Cambell (Django)

> Documento de estudio para explicar el proyecto con palabras sencillas.
> Se construye por partes. **Parte 1: mapa del proyecto.**
>
> Método: todo se basa en leer el código real del repositorio. Las citas son
> `archivo:línea`. Si el código cambia, los números de línea pueden moverse.
> No se muestran claves ni datos personales.

---

## 1. ¿Qué es Django y cómo está armado el proyecto?

**Django** es un *framework* (herramienta que ya trae piezas hechas) para hacer
aplicaciones web con Python. Cambell es un **proyecto Django** llamado `config`,
dividido en **apps** (aplicaciones pequeñas con una responsabilidad cada una).

Analogía: el proyecto es un **edificio** y cada app es una **oficina** con su
propio personal y archivo. Todas comparten la misma recepción (`urls.py`), el
mismo reglamento (`settings.py`) y la misma base de datos.

### 1.1 Carpetas y archivos importantes

| Ruta | Qué es | Para qué sirve en Cambell |
|---|---|---|
| `manage.py` | Script de arranque | Ejecuta comandos: `runserver`, `migrate`, `test`. Configura `config.settings` y llama a Django (`manage.py:7-16`). |
| `config/` | Configuración central del proyecto | Aquí vive el “reglamento” y el “directorio” general. |
| `config/settings.py` | Configuración | Apps instaladas (`:39-61`), middleware (`:63-74`), plantillas (`:78-92`), base de datos (`:98-116`), modelo de usuario (`:145`), estáticos y archivos subidos (`:219-227`). |
| `config/urls.py` | Directorio general de URLs | Reparte las rutas entre apps (`:11-26`) y sirve imágenes públicas de anuncios en desarrollo (`:28-37`). |
| `config/wsgi.py` y `config/asgi.py` | Puertas de entrada del servidor | Conectan el servidor web con Django (`wsgi.py:5-6`, `asgi.py:5-6`). |
| `config/validadores.py` | Validadores compartidos | Reglas que usan modelos, formularios y vistas (`:1-6`). |
| `config/exportacion.py` | Utilidades de exportación | Evita que un texto se interprete como fórmula en Excel/CSV (`:1-6`). |
| `config/limites.py` | Límites de uso | Controla acciones costosas con la caché (`:1-5`). |
| `config/urls_externas.py` | Validación de URLs externas | Solo permite `http`/`https` (`:1-6`). |
| `usuarios/`, `solicitudes/`, `pagos/`, `anuncios/`, `mensajeria/`, `panel_admin/`, `recomendacion/`, `seguridad/`, `tareas/` | Apps del negocio | Cada una agrupa una parte del sistema (ver sección 3). |
| `templates/` | Plantillas HTML | El “formato” de las páginas. `base.html` es el esqueleto común (`:1`, `:46`, `:53`, `:60`, `:63`). |
| `static/` | Archivos estáticos | CSS, JavaScript e imágenes (`settings.py:219-220`). |
| `uploads/` (o `media/`) | Archivos subidos | Documentos, selfies, imágenes de anuncios (`settings.py:226-227`). |
| `docs/` | Documentación | `APENDICES.md` y esta guía. |
| `requirements.txt` | Dependencias | Lista de librerías que hay que instalar. |
| `.env` / `.env.example` | Variables de entorno | Configuración sensible o que cambia por entorno. **No se muestran valores.** |
| `db.sqlite3` (si existe) | Base de datos local | Archivador real cuando se usa SQLite (`settings.py:111-115`). |

### 1.2 Archivos que se repiten dentro de cada app

| Archivo | Qué es | Analogía |
|---|---|---|
| `models.py` | **Modelos**: clases que representan tablas de la base de datos. | El archivo físico con los formularios de cada carpeta. |
| `views.py` | **Vistas**: funciones o clases que atienden una petición y devuelven una respuesta. | El recepcionista que recibe al usuario y decide qué hacer. |
| `urls.py` | **Rutas** de esa app. | El directorio telefónico de la oficina. |
| `forms.py` | **Formularios**: validan y limpian los datos que llegan del navegador. | El filtro de seguridad en la entrada. |
| `servicios.py` | **Capa de servicios**: reglas de negocio separadas de las vistas. | El chef que sigue la receta, sin atender mesas. |
| `admin.py` | Registro de modelos en el admin de Django. | El catálogo del archivo para el administrador. |
| `apps.py` | Configuración de la app. | La placa con el nombre de la oficina. |
| `migrations/` | **Migraciones**: instrucciones versionadas para cambiar la base de datos. | Los planos de remodelación, en orden y firmados. |
| `tests.py` / `test_*.py` | Pruebas automáticas. | Los simulacros de incendio: comprueban que todo funcione sin romper nada. |

> Nota: `panel_admin` y `tareas` **no tienen `models.py`**: usan los modelos de
> otras apps y trabajos programados. No es un error; es una decisión de diseño.

---

## 2. ¿Qué es una app de Django y qué hace cada una?

Una **app** es un paquete de Python con una responsabilidad concreta. Se registra
en `INSTALLED_APPS` (`config/settings.py:53-60`) para que Django la conozca.

### 2.1 `usuarios` — personas, roles y verificación

Es el corazón de la identidad. Define:

- `Rol` con `CLIENTE`, `TRABAJADOR`, `ADMINISTRADOR`, `ALIADO_COMERCIAL`
  (`usuarios/models.py:41-45`).
- `EstadoVerificacion` con `PENDIENTE`, `APROBADO`, `RECHAZADO`
  (`usuarios/models.py:48-51`).
- `Usuario`, el modelo de persona (`usuarios/models.py:77`), con correo único
  (`:79`), rol (`:80`) y estado de verificación (`:82-84`).
- Otros modelos: `CoberturaTrabajador` (`:345`), `Horario` (`:362`),
  `Archivo` (`:429`), `Verificacion` (`:512`) y `TokenRecuperacion` (`:585`).

También contiene registro, login, permisos, contexto de navegación, cifrado y
la integración con Face++ y Google.

### 2.2 `solicitudes` — el servicio solicitado y su ciclo de vida

- `Solicitud` (`solicitudes/models.py:117`): descripción, zona, categoría,
  precio, estado y las personas involucradas.
- `PrecioCategoria` (`:38`) y `Calificacion` (`:230`).
- Estados en `EstadoSolicitud` (`:97-103`) y urgencia en `Urgencia`
  (`:106-109`).
- Rutas de cliente y trabajador (`solicitudes/urls.py:7-26`).

### 2.3 `pagos` — cobros, ingresos, reembolsos y suscripción

- `MetodoPago` (`pagos/models.py:17`), `Pago` (`:94`), `Reembolso` (`:132`) y
  `Suscripcion` (`:147`).
- Reglas en `pagos/servicios.py`, cobros, ingresos, reportes y suscripción.
- Rutas (`pagos/urls.py:7-23`).

### 2.4 `anuncios` — publicidad del aliado comercial

- `Anuncio` (`anuncios/models.py:12`) con estados `PENDIENTE`, `PUBLICADO`,
  `RECHAZADO` (`:13-16`).
- Reglas en `anuncios/servicios.py` (por ejemplo `crear` en `:42-49`).
- Rutas (`anuncios/urls.py:8-12`).

### 2.5 `mensajeria` — chat y notificaciones

- `Mensaje` (`mensajeria/models.py:10`), `Notificacion` (`:29`) y
  `DispositivoNotificacion` (`:47`).
- Rutas de chat, notificaciones y push (`mensajeria/urls.py:9-24`).

### 2.6 `panel_admin` — pantallas del administrador

No define modelos: **opera** sobre los de otras apps. Agrupa verificaciones,
usuarios, anuncios, reembolsos, reportes y estadísticas
(`panel_admin/urls.py:9-30`).

### 2.7 `recomendacion` — inteligencia artificial

- `RecomendacionIA` (`recomendacion/models.py:13`) guarda los resultados.
- `motor.py` calcula el puntaje de trabajadores y `clasificador.py` clasifica
  la urgencia.
- Rutas (`recomendacion/urls.py:7-10`).

### 2.8 `seguridad` — reportes de comportamiento inseguro

- `ReporteSeguridad` (`seguridad/models.py:10`).
- Ruta para reportar dentro de una solicitud (`seguridad/urls.py:8-13`).

### 2.9 `tareas` — trabajos programados

No tiene modelos ni vistas públicas. Contiene tareas que se ejecutan por
comando o por programador (`tareas/trabajos.py:1-10`).

---

## 3. Recorrido de una petición (ejemplo real: registrarse)

Cuando escribes `http://127.0.0.1:8000/registro` ocurre esta cadena:

```
Navegador
  → config/urls.py (directorio general)
  → usuarios/urls.py (directorio de la app)
  → usuarios/views.py::registro (vista)
  → usuarios/forms.py::RegistroForm (validación)
  → usuarios/models.py::Usuario (modelo)
  → ORM → base de datos (INSERT)
  → templates/usuarios/registro.html (plantilla)
  → respuesta HTML o redirección
```

### Paso a paso con el código real

1. **URL general.** `config/urls.py:25` incluye `usuarios.urls` en la raíz.
2. **URL de la app.** `usuarios/urls.py:13` conecta `registro` con
   `views.registro`.
3. **Vista.** `usuarios/views.py:98` define `registro`. Si ya hay sesión,
   redirige (`:99-100`). Si el método es POST, crea el formulario con los datos
   y archivos (`:102-103`).
4. **Formulario.** `usuarios/forms.py:69` define `RegistroForm`. `is_valid()`
   ejecuta las validaciones (`clean_*` y `clean`). Si todo está bien, `save()`
   (`:288`) crea el usuario, cifra la contraseña con `set_password` (`:290`) y
   asigna el estado según el rol (`:291-295`).
5. **Modelo y ORM.** `usuarios/models.py:77` define `Usuario`. El **ORM**
   (Object-Relational Mapping) es el traductor entre objetos Python y tablas;
   al llamar `usuario.save()` se genera el `INSERT` o `UPDATE`.
6. **Base de datos.** SQLite por defecto (`config/settings.py:111-115`) o MySQL
   si `DB_ENGINE=mysql` (`:98-109`).
7. **Plantilla.** Si es GET, la vista renderiza
   `templates/usuarios/registro.html` (`usuarios/views.py:127-139`), que
   extiende `base.html` (`registro.html:1`) y dibuja el formulario en `:49`,
   con `{% csrf_token %}` en `:51`.
8. **Respuesta.** Tras un registro válido, redirige al login
   (`usuarios/views.py:123`); si no, vuelve a mostrar el formulario con errores.

### Segundo ejemplo corto: crear un anuncio

1. `anuncios/urls.py:10` → `views.nuevo`.
2. `anuncios/views.py:24-40` recibe el POST.
3. `anuncios/forms.py:10-40` valida título, descripción e imagen.
4. `anuncios/servicios.py:42-49` crea el anuncio en estado `PENDIENTE`.
5. `anuncios/models.py:12` representa la tabla.
6. `templates/anuncios/formulario.html:21-47` muestra el formulario.

---

## 4. ¿Cómo se relaciona con MVC/MTV y con `main.py` / `modules` / `services` / `models`?

Django usa el patrón **MTV**: Modelo–Plantilla–Vista. En otros lenguajes se llama
**MVC**: Modelo–Vista–Controlador. Son la misma idea con nombres cambiados:

| Idea | MVC clásico | Django (MTV) | En Cambell |
|---|---|---|---|
| Datos y reglas de la tabla | Modelo | **Modelo** | `models.py` |
| Lo que se muestra | Vista | **Plantilla** | `templates/` |
| Quien recibe y coordina | Controlador | **Vista** | `views.py` |
| Reglas de negocio complejas | Servicio | **Servicio** (capa extra) | `servicios.py` |
| Directorio de rutas | Router | **URLconf** | `urls.py` |

Equivalencia con una estructura tipo `main.py` / `modules` / `services` / `models`:

| Estructura genérica | En este proyecto |
|---|---|
| `main.py` (arranque) | `manage.py:7-16` + `config/wsgi.py:5-6` |
| `modules/` o `controllers/` | Cada app + `urls.py` + `views.py` |
| `services/` | `servicios.py` de cada app (p. ej. `solicitudes/servicios.py:1`) |
| `models/` | `models.py` + `migrations/` |
| `config/` | `config/settings.py` |
| `templates/` | `templates/` |

La diferencia clave: en Cambell las vistas **no** contienen toda la lógica. Las
reglas delicadas viven en `servicios.py`. Eso permite probarlas sin abrir el
navegador y evita repetir código.

---

## 5. Qué queda pendiente y qué no se verificó

- Esta parte se basó en **lectura del código**, no en ejecutar cada pantalla.
- No se abrieron claves ni datos personales.
- Los números de línea corresponden al estado actual; si se edita el archivo,
  pueden cambiar.
- La explicación de la base de datos aplica a SQLite y a MySQL según
  `config/settings.py:98-116`; no se comprobó aquí una instalación MySQL real.

**Siguiente parte:** ítems 5, 6, 7, 8 y 10 de la lista de chequeo, con dónde
está cada uno, cómo explicarlo en 30-60 segundos, conceptos técnicos y posibles
preguntas del instructor.

---

# PARTE 2 — ÍTEMS 5, 6, 7, 8 Y 10

> **Lista de chequeo:** esta parte sigue los cinco ítems de la lista, en ese
> orden. Cada ítem indica qué se demuestra y dónde está en el código.
>
> | Ítem | Qué se demuestra en esta parte |
> |---|---|
> | 5 | El proyecto se ejecuta correctamente y no presenta errores al iniciar. |
> | 6 | CRUD funcional: crear, consultar, actualizar y eliminar. |
> | 7 | Validación de datos de entrada y control de errores con `try/except`. |
> | 8 | Estructura clara de carpetas y archivos. |
> | 10 | Reportes y consultas: filtrado, ordenamiento y búsqueda por criterio. |
>
> **Seguridad** (hash, CSRF y sesiones) va en una sección aparte al final,
> porque no es uno de los cinco ítems y aplica a todo el proyecto.
>
> **Cómo leer:** cada ítem tiene (a) dónde está en el código, (b) una
> explicación de 30-60 segundos, (c) los conceptos que debes saber explicar y
> (d) preguntas probables del instructor. Las citas son `archivo:línea`.

---

## ÍTEM 5 — El proyecto se ejecuta correctamente y no presenta errores al iniciar

### a) Dónde está y cómo verlo funcionando

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| Punto de entrada | `manage.py:7-16` | Configura `DJANGO_SETTINGS_MODULE` y entrega los argumentos a Django. |
| Configuración | `config/settings.py:8-9` | Calcula `BASE_DIR` y carga el archivo `.env`. |
| Modo y clave | `config/settings.py:27-34` | Lee `DEBUG` y `SECRET_KEY`; con `DEBUG=False` la clave es obligatoria. |
| Base de datos | `config/settings.py:97-116` | SQLite por defecto (`db.sqlite3`); MySQL/MariaDB si `DB_ENGINE=mysql`. |
| Dependencias | `requirements.txt:3-18` | Versiones fijas de Django, reportes, cifrado, OAuth y Firebase. |
| Comandos oficiales | `README.md:201-220` | Secuencia de instalación, migraciones, pruebas y arranque. |
| Rutas del proyecto | `config/urls.py:11-24` | Conecta cada app y el panel de administración. |

**Secuencia mínima para demostrar el arranque:**

```bash
source .venv/bin/activate
python manage.py check
python manage.py migrate --check
python manage.py runserver
```

- `check` revisa configuración, rutas y modelos **sin** encender el servidor.
- `migrate --check` confirma que no hay cambios de base de datos sin aplicar.
- `runserver` levanta el servidor de desarrollo en `http://127.0.0.1:8000/`
  (`README.md:218-220`).

**Pruebas:**

```bash
python manage.py test
```

Está documentado en `README.md:217`. Los archivos de prueba viven dentro de cada
app, por ejemplo `usuarios/test_errores.py`, `panel_admin/test_estadisticas.py`
y `mensajeria/test_push.py`.

**Verificación hecha en esta revisión:** ejecuté `python manage.py check` y
respondió `System check identified no issues (0 silenced).`; también ejecuté
`python manage.py migrate --check` y no reportó migraciones pendientes.

### b) Explicación de 30-60 segundos

> “El arranque es como abrir un restaurante: primero se instalan las
> dependencias, que son los ingredientes; luego se aplican las migraciones, que
> son las recetas de la base de datos; después se hace una inspección con
> `check`, que revisa configuración, rutas y modelos sin abrir las puertas; y
> solo entonces se enciende el servidor con `runserver`. Si falta Django,
> `manage.py` avisa cómo instalarlo. Las pruebas se corren con
> `python manage.py test`. En esta revisión `check` pasó sin errores y no había
> migraciones pendientes.”

### c) Conceptos que debes saber explicar

- **Entorno virtual (`.venv`):** caja aislada donde se instalan las librerías
  del proyecto, para no mezclarlas con las del sistema (`README.md:203-206`).
- **Dependencia:** librería que el proyecto necesita para funcionar. Se
  declaran con versión fija en `requirements.txt`.
- **`manage.py`:** puente entre la terminal y Django. Recibe órdenes como
  `check`, `migrate`, `test` o `runserver` (`manage.py:7-16`).
- **`check`:** inspección de solo lectura. No crea tablas ni atiende usuarios.
- **`migrate`:** aplica a la base los cambios descritos por las migraciones.
- **`runserver`:** servidor de desarrollo. No es para producción.
- **`test`:** ejecuta las pruebas automáticas y crea una base temporal.
- **`DEBUG`:** modo de desarrollo. Con `DEBUG=False` el proyecto exige
  `SECRET_KEY` y activa HTTPS y cookies seguras (`config/settings.py:27-34`,
  `:121-130`).
- **SQLite:** base de datos en un solo archivo (`db.sqlite3`), cómoda para
  desarrollo (`config/settings.py:111-115`).

### d) Preguntas probables del instructor

1. **¿Con qué comando se inicia el proyecto?**
   Con `python manage.py runserver` (`README.md:218`).
2. **¿Qué diferencia hay entre `check` y `runserver`?**
   `check` solo valida configuración, rutas y modelos; `runserver` además abre
   el puerto y atiende peticiones.
3. **¿Qué pasa si falta una dependencia?**
   `manage.py` captura el `ImportError` y muestra el mensaje para activar el
   entorno e instalar `requirements.txt` (`manage.py:9-15`).
4. **¿Dónde se configura la base de datos?**
   En `config/settings.py:97-116`; por defecto usa SQLite y permite MySQL con
   `DB_ENGINE=mysql`.
5. **¿Cómo sabes que la base está al día?**
   Con `python manage.py migrate --check`: si no hay salida de error, no hay
   migraciones pendientes.
6. **¿Cómo se ejecutan las pruebas?**
   Con `python manage.py test` (`README.md:217`).
7. **¿Por qué `DEBUG=False` exige `SECRET_KEY`?**
   Porque en producción no se puede usar una clave fija de desarrollo; el
   proyecto lanza un error claro si falta (`config/settings.py:27-34`).
8. **¿Qué significa “no presenta errores al iniciar”?**
   Que `check` no reporta problemas, que las migraciones están aplicadas y que
   el servidor responde en la URL local.

---

## ÍTEM 6 — CRUD funcional

### a) Dónde está y cómo verlo funcionando

El CRUD completo de **anuncios** está en la app `anuncios`:

| Operación | Ruta y vista | Servicio |
|---|---|---|
| **Crear** | `/anuncios/mios/nuevo` → `anuncios/views.py:23-40` | `crear` (`anuncios/servicios.py:42-49`) |
| **Consultar** | `/anuncios/mios` → `anuncios/views.py:16-20` | `listar_del_aliado` (`anuncios/servicios.py:9-10`) |
| **Actualizar** | `/anuncios/mios/<id>/editar` → `anuncios/views.py:43-72` | `editar` (`anuncios/servicios.py:52-65`) |
| **Eliminar** | `/anuncios/mios/<id>/eliminar` → `anuncios/views.py:75-84` | `eliminar` (`anuncios/servicios.py:68-70`) |

- Rutas: `anuncios/urls.py:8-12`.
- Formulario: `AnuncioForm` (`anuncios/forms.py:10-39`).
- Modelo y estados `PENDIENTE`, `PUBLICADO`, `RECHAZADO`:
  `anuncios/models.py:12-16` y `:30`.
- Excepción propia: `ErrorAnuncio` (`anuncios/servicios.py:5-6`).
- Moderación del administrador: `/admin/anuncios`
  (`panel_admin/urls.py:20-22`) y vistas `panel_admin/views.py:190-220`.
- Plantilla con CSRF: `templates/anuncios/formulario.html:23`.

**Roles para la demo:** el aliado comercial (`ALIADO_COMERCIAL`) entra a
`/anuncios/mios`; el administrador (`ADMINISTRADOR`) entra a `/admin/anuncios`
para aprobar o rechazar. Un cliente o un trabajador reciben `403`.

> **Honestidad:** el “read” es el listado de anuncios del aliado; no hay una
> pantalla separada de detalle. Con eso se cubren las cuatro operaciones del
> CRUD.

### b) Explicación de 30-60 segundos

> “El CRUD de anuncios está separado en capas. La vista recibe la petición y
> decide si es GET o POST; el formulario valida; y la capa de servicios contiene
> la regla de negocio: todo anuncio nace `PENDIENTE`, toda edición vuelve a
> `PENDIENTE` y solo el administrador lo publica o lo rechaza. Si el anuncio no
> existe o no pertenece al aliado, el servicio lanza `ErrorAnuncio`, una
> excepción propia; la vista la captura con `try/except`, muestra el mensaje y
> redirige, en vez de romper la página. Eliminar solo acepta POST y exige el
> token CSRF.”

### c) Conceptos que debes saber explicar

- **CRUD:** siglas de Crear, Leer, Actualizar y Eliminar. Es el ciclo básico de
  cualquier dato. Ejemplo: crear un anuncio, listarlo, editarlo y borrarlo.
- **Capa de servicios:** archivo donde viven las reglas de negocio, separado de
  la vista. Analogía: el chef sigue la receta; el mesero (la vista) solo atiende.
  En Cambell: `anuncios/servicios.py`.
- **Excepción:** aviso de que algo salió mal. `raise` la lanza; `try/except` la
  atrapa para responder con un mensaje amable.
- **Excepción propia (`ErrorAnuncio`):** error de negocio con un mensaje listo
  para la persona. No es un fallo técnico; es una regla incumplida.
- **`try/except`:** bloque que intenta algo y, si falla con el error esperado,
  ejecuta un plan B. Ejemplo: `anuncios/views.py:45-49`.
- **`messages`:** cola de avisos que se muestra en la siguiente pantalla (éxito o
  error). Ejemplo: `anuncios/views.py:29-32`.
- **Decorador:** función que envuelve a otra para agregar una regla. Ejemplo:
  `@rol_requerido(Rol.ALIADO_COMERCIAL)` (`anuncios/views.py:13`).
- **`@require_POST`:** solo permite peticiones POST. Evita que alguien borre un
  anuncio con solo abrir un enlace (`anuncios/views.py:75`).
- **Redirección (`redirect`):** respuesta que le dice al navegador “ve a otra
  pantalla”. Se usa después de un POST exitoso para evitar reenviar el formulario.

### d) Preguntas probables del instructor

1. **¿Dónde está el “read” del CRUD?**
   En el listado `/anuncios/mios`, que consulta con `listar_del_aliado`
   (`anuncios/views.py:16-20`; `anuncios/servicios.py:9-10`).
2. **¿Por qué separar la vista del servicio?**
   Porque la regla de negocio se puede probar y reutilizar sin depender del
   navegador; la vista queda corta y clara.
3. **¿Qué pasa si intento editar el anuncio de otro aliado?**
   `buscar_del_aliado` filtra por `anuncio_id` y por `aliado`
   (`anuncios/servicios.py:28-33`). Si no coincide, lanza `ErrorAnuncio` y se
   comporta como si no existiera.
4. **¿Por qué toda edición vuelve a `PENDIENTE`?**
   Porque el contenido cambió y debe revisarlo un administrador
   (`anuncios/servicios.py:52-61`).
5. **¿Por qué eliminar es solo POST?**
   Porque cambia datos. Un GET debe ser seguro y no modificar nada; además el
   POST exige el token CSRF.
6. **¿Qué diferencia hay entre un error 404 y `ErrorAnuncio`?**
   El 404 es “la URL o el recurso no existe” a nivel web; `ErrorAnuncio` es una
   regla de negocio que la vista convierte en un mensaje y una redirección.

---

## ÍTEM 7 — Validación de datos de entrada y control de errores con `try/except`

### a) Dónde está y cómo verlo funcionando

**1. La estructura nace del ORM y las migraciones**

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| Modelo de persona | `usuarios/models.py:77-189` | Define la tabla `usuarios`: correo único (`:79`), rol (`:80`), estado de verificación (`:82-84`), bloqueo (`:175`) e intentos fallidos (`:181-182`). |
| Creación de usuarios | `usuarios/models.py:54-74` | `UsuarioManager` centraliza la creación y llama a `set_password` (`:62`). |
| Migraciones | `usuarios/migrations/0001_initial.py` a `0006_foto_perfil_formatos.py` | Historial versionado de los cambios de la tabla. Ejemplo: `0002_...py:12-22` agrega dos campos; `0003_...py:18-19` crea una tabla nueva. |

**2. Los datos se validan antes de guardar**

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| Formulario de registro | `usuarios/forms.py:69-131` | `RegistroForm` declara los campos y sus reglas. |
| Limpieza y guardado | `usuarios/forms.py:192-231` y `:288-300` | `clean_*` valida campo por campo; `save` cifra la contraseña y asigna el estado según el rol. |
| Formulario de anuncios | `anuncios/forms.py:10-39` | Valida título, descripción e imagen antes de crear o editar. |
| Filtros de la URL | `solicitudes/filtros.py:13-54` | Limpia localidad, barrio, categoría y precios, y comprueba que el barrio pertenezca a la localidad. |
| Validadores compartidos | `config/validadores.py:94`, `:117`, `:138`, `:162`, `:179`, `:214` | Funciones como `limpiar_texto`, `validar_nombre`, `limpiar_correo` y `validar_password_fuerte`. |
| Validación de archivos | `usuarios/validadores.py:114-148` | Revisa tamaño, extensión, tipo MIME, contenido real y dimensiones de una imagen o PDF. |

**3. Los errores se controlan con `try/except`**

| Caso | Dónde está | Qué hace el código |
|---|---|---|
| Editar o borrar un anuncio ajeno | `anuncios/views.py:45-49` y `:78-84` | Captura `ErrorAnuncio`, muestra el mensaje y redirige. |
| Buscar un anuncio que no existe | `anuncios/servicios.py:21-33` | Convierte `Anuncio.DoesNotExist` en `ErrorAnuncio`. |
| Aceptar, rechazar o finalizar una solicitud | `solicitudes/views_trabajador.py:65-71`, `solicitudes/views_cierre.py:29-34` | Captura `ErrorSolicitud` y avisa sin romper la página. |
| Fecha inválida en un reporte | `pagos/views_ingresos.py:20-25`, `solicitudes/historial.py:41-46` | Devuelve `None` en vez de lanzar un error. |
| Rango de fechas inválido | `pagos/views_ingresos.py:56-61` | Captura `ErrorPago` y redirige con mensaje. |
| Falla la generación de un PDF/Excel | `pagos/views_ingresos.py:64-75`, `solicitudes/historial.py:284-289` | Captura la excepción, la registra y muestra “No se pudo generar el reporte”. |
| Falla una API externa | `usuarios/antecedentes.py:78-90`, `usuarios/estrategias_verificacion.py:57-78` | Captura el error y usa un plan B: queda `PENDIENTE` o se revisa a mano. |
| Pago duplicado | `pagos/cobros.py:88-90` | Captura `IntegrityError` y lo convierte en `ErrorPago`. |

**URL para demostrar la validación:** `http://127.0.0.1:8000/registro` (sin
sesión). Prueba un correo repetido, una contraseña débil o una foto demasiado
grande: el formulario vuelve con el mensaje y **no guarda**. El resultado de las
tablas se ve en `http://127.0.0.1:8000/django-admin/` con rol `ADMINISTRADOR`.

### b) Explicación de 30-60 segundos

> “En Cambell la validación ocurre en tres capas. Primero, el ORM y las
> migraciones definen la estructura: cada modelo es una tabla y cada cambio se
> versiona en una migración. Segundo, los formularios y validadores revisan lo
> que llega del navegador: correo único, contraseña fuerte, precio válido o
> tamaño de la foto; si algo falla lanzan `ValidationError` y no se guarda nada.
> Tercero, las reglas de negocio lanzan excepciones propias, como
> `ErrorAnuncio` o `ErrorSolicitud`, y las vistas las capturan con `try/except`
> para mostrar un mensaje amable. Si falla un servicio externo, también se
> captura y se usa un plan B.”

### c) Conceptos que debes saber explicar

- **ORM (Object-Relational Mapping):** traductor entre objetos de Python y
  tablas de la base de datos. Analogía: es el intérprete entre tú, que hablas
  Python, y la base de datos, que habla SQL. Ejemplo: `Usuario.objects.create(...)`
  termina en un `INSERT`.
- **Modelo:** clase de Python que representa una tabla. Cada atributo es una
  columna; cada objeto es una fila. Ejemplo: `Usuario` (`usuarios/models.py:77`).
- **Migración:** archivo que describe un cambio de estructura (crear tabla,
  añadir campo). Analogía: el plano de una remodelación, con fecha y orden. Se
  genera con `makemigrations` y se aplica con `migrate`.
- **`ModelForm`:** formulario que se construye a partir de un modelo. Aprovecha
  las reglas del modelo y añade validaciones propias.
- **`is_valid()` y `cleaned_data`:** `is_valid()` ejecuta todas las validaciones;
  `cleaned_data` es el diccionario con los datos ya limpios y convertidos.
- **Validador:** función que recibe un valor y lanza `ValidationError` si no
  cumple. Ejemplo: `validar_password_fuerte` (`config/validadores.py:214`).
- **`ValidationError`:** excepción que usa Django para decir “este dato no sirve”.
  El formulario la captura y la muestra como error, sin romper la página.
- **`try/except`:** intenta una operación y, si ocurre el error esperado,
  ejecuta un plan B. `except` no debe usarse para esconder errores de
  programación; aquí se usa para errores de negocio y de servicios externos.
- **Excepción propia:** error con nombre del dominio (`ErrorAnuncio`,
  `ErrorSolicitud`, `ErrorPago`) que lleva un mensaje entendible.
- **`DoesNotExist`:** excepción que lanza el ORM cuando la fila no existe; se
  convierte en una excepción propia para no filtrar detalles técnicos.
- **`IntegrityError`:** error de la base cuando se rompe una regla, por ejemplo
  un pago duplicado (`pagos/cobros.py:88-90`).

### d) Preguntas probables del instructor

1. **¿Dónde se valida realmente un dato?**
   En el servidor, con el formulario y los validadores. El HTML (`required`,
   `maxlength`) es solo una ayuda; se puede saltar.
2. **¿Qué pasa si un dato no cumple?**
   Se lanza `ValidationError`, el formulario se marca inválido y se vuelve a
   mostrar con el mensaje; no se guarda.
3. **¿Para qué sirve `try/except`?**
   Para convertir un error esperado en una respuesta amable: mensaje y
   redirección, sin mostrar un stacktrace ni romper la página.
4. **¿Qué diferencia hay entre `ValidationError` y `ErrorAnuncio`?**
   `ValidationError` es un dato de formulario inválido; `ErrorAnuncio` es una
   regla de negocio incumplida, por ejemplo editar un anuncio ajeno.
5. **¿Por qué el correo es único?**
   Porque `correo` tiene `unique=True` (`usuarios/models.py:79`); la base rechaza
   duplicados aunque dos peticiones lleguen casi al mismo tiempo.
6. **¿Qué pasa si falla la API de antecedentes?**
   Se captura la excepción y el resultado queda `PENDIENTE`; no se rompe la
   vista (`usuarios/antecedentes.py:78-90`).
7. **¿Qué diferencia hay entre `makemigrations` y `migrate`?**
   `makemigrations` crea el archivo con el cambio; `migrate` lo aplica a la base.
8. **¿Cómo agregarías un campo nuevo?**
   Se agrega al modelo, se ejecuta `makemigrations`, se revisa el archivo generado
   y se ejecuta `migrate`.
9. **¿Capturas todas las excepciones con `except Exception`?**
   Solo en fronteras donde hay un plan B claro, como una API externa o la
   generación de un reporte; allí se registra el error con `logger`. No se usa
   para ocultar fallos de programación en la lógica normal.

---

## ÍTEM 8 — Estructura clara de carpetas y archivos

### a) Dónde está y cómo verlo funcionando

```text
CAMBELL/
├── manage.py              # entrada de comandos
├── requirements.txt       # dependencias con versión fija
├── README.md              # instalación y puesta en marcha
├── .env.example           # nombres de variables, sin valores reales
├── config/                # configuración del proyecto
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py / asgi.py
├── usuarios/              # personas, roles y verificación
├── solicitudes/           # solicitudes y su ciclo de vida
├── pagos/                 # pagos, ingresos y suscripción
├── mensajeria/            # chat y notificaciones
├── anuncios/              # CRUD del aliado comercial
├── panel_admin/           # pantallas del administrador
├── recomendacion/         # motor de recomendación e IA
├── seguridad/             # reportes de seguridad
├── tareas/                # trabajos programados
├── templates/             # HTML organizado por app
├── static/                # CSS, JS, imágenes y librerías
├── uploads/               # archivos subidos (datos locales)
└── docs/                  # documentación del proyecto
```

| Pieza | Archivo y líneas | Qué aporta |
|---|---|---|
| Punto de entrada | `manage.py:7-16` | Un solo archivo para ejecutar todos los comandos. |
| Configuración central | `config/settings.py:8-9` | `BASE_DIR` y carga del `.env`. |
| Apps instaladas | `config/settings.py:39-61` | Lista explícita de las apps de Django y de Cambell. |
| Rutas principales | `config/urls.py:11-24` | Cada app se conecta con `include(...)`. |
| Plantillas | `config/settings.py:78-82` | Carpeta global `templates/`. |
| Archivos estáticos | `config/settings.py:219-220` | Carpeta `static/` para CSS, JS e imágenes. |
| Archivos subidos | `config/settings.py:226-227` | Carpeta `uploads/` para documentos, selfies y anuncios. |
| Pruebas | `usuarios/test_errores.py`, `panel_admin/test_estadisticas.py`, `mensajeria/test_push.py` | Cada app tiene sus pruebas al lado del código. |
| Documentación | `docs/GUIA_SUSTENTACION.md`, `docs/APENDICES.md` | Explicación y anexos del proyecto. |

Cada app sigue el mismo patrón. Por ejemplo, `anuncios/` contiene:

- `models.py` — la tabla y sus reglas (`anuncios/models.py:12`).
- `forms.py` — la validación del formulario (`anuncios/forms.py:10`).
- `views.py` — las pantallas (`anuncios/views.py:16`).
- `servicios.py` — las reglas de negocio (`anuncios/servicios.py:9`).
- `urls.py` — las rutas (`anuncios/urls.py:8`).
- `tests.py` — las pruebas (`anuncios/tests.py`).
- `migrations/` — el historial de cambios de la base.

### b) Explicación de 30-60 segundos

> “Django organiza el proyecto por apps. `config` es la administración central:
> settings, rutas y servidores. Cada app es como una oficina especializada:
> `usuarios`, `solicitudes`, `pagos`, `mensajeria`, `anuncios`, `panel_admin`,
> `recomendacion`, `seguridad` y `tareas`. Dentro de cada oficina hay archivos
> con responsabilidades claras: modelos, formularios, vistas, servicios, rutas,
> migraciones y pruebas. Las plantillas, los estáticos y los archivos subidos
> están centralizados en `templates/`, `static/` y `uploads/`. Así cualquiera
> encuentra rápido dónde está cada cosa y se evita un archivo gigante.”

### c) Conceptos que debes saber explicar

- **Proyecto vs. app:** el proyecto es el edificio completo (`config`); cada app
  es un departamento con una responsabilidad (`usuarios`, `pagos`, etc.).
- **Paquete:** carpeta con un `__init__.py` que Python trata como módulo.
- **`INSTALLED_APPS`:** lista que le dice a Django qué apps existen
  (`config/settings.py:39-61`).
- **`ROOT_URLCONF`:** archivo de rutas principal; aquí `config/urls.py`.
- **`BASE_DIR`:** ruta raíz del proyecto; se usa para `.env`, `templates`,
  `static` y `uploads` (`config/settings.py:8`).
- **Separación de responsabilidades:** cada archivo tiene un trabajo:
  `models.py` datos, `forms.py` validación, `views.py` peticiones,
  `servicios.py` reglas, `urls.py` rutas.
- **Carpeta `migrations/`:** historial versionado de la base, dentro de cada app.
- **`templates/`, `static/`, `uploads/`:** recursos compartidos, no código de
  lógica.
- **`.env`:** configuración secreta local; no se sube al repositorio. Solo se
  versiona `.env.example` con los nombres.

### d) Preguntas probables del instructor

1. **¿Cuál es la diferencia entre proyecto y app?**
   El proyecto contiene la configuración y agrupa las apps; cada app agrupa una
   responsabilidad concreta.
2. **¿Dónde se registran las apps?**
   En `INSTALLED_APPS` (`config/settings.py:39-61`).
3. **¿Dónde están las rutas?**
   La principal en `config/urls.py:11-24`; cada app tiene su `urls.py`.
4. **¿Dónde están las plantillas?**
   En `templates/`, organizadas por app (`config/settings.py:78-82`).
5. **¿Por qué existe `servicios.py`?**
   Para sacar las reglas de negocio de la vista y poder probarlas y
   reutilizarlas.
6. **¿Dónde están las migraciones?**
   En la carpeta `migrations/` de cada app.
7. **¿Por qué `.env` no está en el repositorio?**
   Porque contiene claves y datos sensibles; se documenta con `.env.example`.
8. **¿Cómo saber qué apps componen el proyecto?**
   Leyendo `INSTALLED_APPS` y el árbol de carpetas.

---

## ÍTEM 10 — Reportes y consultas: filtrado, ordenamiento y búsqueda

### a) Dónde está y cómo verlo funcionando

#### 10.1 Consultas con filtros, orden y búsqueda

| Caso | Archivo y líneas | Qué hace |
|---|---|---|
| Solicitudes disponibles | `solicitudes/filtros.py:13-54` | Lee `localidad`, `barrio`, `categoria`, `precio_min`, `precio_max` y `orden`; valida combinaciones. |
| Consulta de disponibles | `solicitudes/consultas.py:11-37` | Filtra por estado `PENDIENTE`, agrega condiciones y ordena por fecha. |
| Vista de disponibles | `solicitudes/views_trabajador.py:24-59` | Pasa los filtros al formulario y a la consulta. |
| Historial con filtros | `solicitudes/historial.py:48-84` | Filtra por estado y rango de fechas; descarta valores inválidos. |
| Historial del cliente | `solicitudes/views.py:54-67` | Lista y exporta el historial del cliente. |
| Historial del trabajador | `solicitudes/views_trabajador.py:121-134` | Lista y exporta el historial del trabajador. |
| Búsqueda de usuarios | `panel_admin/servicios.py:87-113` | Filtra por rol, localidad, estado, cuenta, texto (`q`) y fechas. |
| Vista de usuarios | `panel_admin/views.py:106-129` | Arma los filtros y los muestra en pantalla. |
| Estadísticas con filtros | `panel_admin/estadisticas.py:125-146` y `:152` | Normaliza fechas y filtra por rol, estado de solicitud, estado de pago y rango. |
| Vista de estadísticas | `panel_admin/views.py:288-328` | Lee los filtros de la URL y calcula el reporte. |

- **Ordenamiento:** `order_by("-fecha_creacion", "-id")` en
  `solicitudes/consultas.py:35-37`; `order_by("-id")` en
  `panel_admin/servicios.py:113`.
- **Búsqueda por texto:** `Q(nombre__icontains=...) |
  Q(correo__icontains=...) | Q(telefono__icontains=...)`
  (`panel_admin/servicios.py:103-106`).
- **Rutas:** `/solicitudes/disponibles` (`solicitudes/urls.py:17`),
  `/admin/usuarios` (`panel_admin/urls.py:12`) y `/admin/estadisticas`
  (`panel_admin/urls.py:31`).

**URL de ejemplo (trabajador aprobado):**

```text
/solicitudes/disponibles?localidad=Usaquén&categoria=PLOMERIA&precio_min=20000&precio_max=80000&orden=recientes
```

**URL de ejemplo (administrador):**

```text
/admin/usuarios?q=ana&rol=TRABAJADOR&cuenta=activos
/admin/estadisticas?rol=CLIENTE&estado_solicitud=COMPLETADA&desde=2026-01-01&hasta=2026-12-31
```

#### 10.2 Exportaciones: PDF, Excel y CSV

| Exportación | Lógica | Vista / ruta | Rol |
|---|---|---|---|
| Ingresos del trabajador (CSV, Excel, PDF) | `pagos/reportes.py:83-107` (CSV), `:109-174` (Excel), `:176-262` (PDF), `:266-278` (selector) | `/pagos/ingresos/exportar?formato=pdf` → `pagos/views_ingresos.py:41-81` | `TRABAJADOR` aprobado |
| Historial del cliente (PDF) | `solicitudes/historial.py:176-253` y `:255-296` | `/solicitudes/mis-solicitudes/historial/pdf` → `solicitudes/views.py:66-67` | `CLIENTE` |
| Historial del trabajador (PDF) | `solicitudes/historial.py:176-253` y `:255-296` | `/solicitudes/mis-trabajos/historial/pdf` → `solicitudes/views_trabajador.py:133-134` | `TRABAJADOR` aprobado |
| Estadísticas (PDF o Excel) | `panel_admin/estadisticas.py:299` (PDF), `:441` (Excel), `:598` (selector) | `/admin/estadisticas/exportar/pdf` o `/excel` → `panel_admin/views.py:331-359` | `ADMINISTRADOR` |

- Escape de fórmulas: `config/exportacion.py:11` y `:23-30`.
- Límite de exportaciones: `config/settings.py:333-336` y
  `config/limites.py:9-18` (función `permitir`).
- Respuesta de descarga: `Content-Disposition: attachment`
  (`pagos/views_ingresos.py:77-80`).

**Cómo demostrarlo:** entra como trabajador aprobado a `/pagos/ingresos`, elige
un rango de fechas y descarga PDF, Excel y CSV. Repite la descarga más de 10
veces en un minuto para ver el aviso de límite
(`pagos/views_ingresos.py:42-50`). Como administrador, abre
`/admin/estadisticas`, combina filtros y descarga PDF o Excel.

### b) Explicación de 30-60 segundos

> “La pantalla de solicitudes disponibles recibe los filtros por la URL. Un
> formulario los limpia y valida: por ejemplo, que el barrio pertenezca a la
> localidad y que el precio mínimo no sea mayor que el máximo. Luego la consulta
> arma un `QuerySet`: empieza con las solicitudes `PENDIENTES` y va agregando
> `filter` solo si hay filtro. Para el precio usa `Q`, que permite decir ‘sin
> precio o mayor que el mínimo’. `select_related` trae al cliente en la misma
> consulta y `order_by` define el orden. La misma consulta filtrada alimenta los
> reportes: CSV con `csv`, Excel con `openpyxl` y PDF con `reportlab`, generados
> en memoria y descargados con `Content-Disposition: attachment`. Hay límite de
> descargas por minuto y protección contra fórmulas.”

### c) Conceptos que debes saber explicar

- **`QuerySet`:** lista perezosa de resultados de una consulta. No va a la base
  hasta que se recorre o se convierte en lista. Analogía: la orden de compra; el
  supermercado la surte cuando la usas.
- **`filter()`:** agrega una condición `WHERE`. Se puede encadenar.
- **`Q`:** permite combinar condiciones con `OR`, `AND` y negaciones. Ejemplo:
  `Q(precio_ofertado__isnull=True) | Q(precio_ofertado__gte=precio_min)`
  (`solicitudes/consultas.py:26-33`).
- **`select_related`:** trae en la misma consulta los datos de una relación
  (cliente). Evita el problema “N+1 consultas”.
- **`order_by`:** define el orden. `-fecha_creacion` significa descendente.
- **`__icontains`:** búsqueda de texto que ignora mayúsculas y minúsculas
  (`panel_admin/servicios.py:103-106`).
- **`__date` / `__gte` / `__lte`:** filtros por fecha y por rango.
- **Formulario con `GET`:** los filtros viajan en la URL, no en el cuerpo. Por eso
  se pueden compartir o guardar como enlace.
- **Paginación:** la pantalla de disponibles **no** pagina; trae todas las
  coincidencias. Es un punto honesto que puedes mencionar si te preguntan por
  rendimiento.
- **CSV:** archivo de texto con valores separados por comas. Se genera con
  `csv.writer` (`pagos/reportes.py:86-103`).
- **`StringIO` / `BytesIO`:** “archivos” en memoria. `StringIO` maneja texto;
  `BytesIO`, bytes (PDF o Excel). Evitan crear archivos en el disco.
- **`openpyxl` y `reportlab`:** librerías que crean Excel y PDF
  (`pagos/reportes.py:7-13`).
- **Tipo MIME y `Content-Disposition`:** etiqueta del archivo y orden de
  descarga (`application/pdf`, `text/csv`, `attachment`).
- **BOM (`\ufeff`):** marca invisible al inicio del CSV para que Excel reconozca
  UTF-8 y muestre bien las tildes (`pagos/reportes.py:104-105`).
- **Inyección de fórmulas:** si un texto de usuario empieza por `=`, `+`, `-` o
  `@`, Excel podría ejecutarlo como fórmula. `texto_seguro` le antepone un
  apóstrofo (`config/exportacion.py:23-30`).
- **Límite de uso (rate limit):** máximo de exportaciones por minuto y por
  usuario. Protege el servidor de descargas masivas (`config/limites.py:9-18`).

### d) Preguntas probables del instructor

1. **¿Qué es un `QuerySet` y cuándo se ejecuta?**
   Es una consulta perezosa; se ejecuta cuando se recorre, se cuenta o se pasa a
   la plantilla.
2. **¿Para qué sirve `Q`?**
   Para combinar condiciones, especialmente `OR`, que `filter` solo no permite.
3. **¿Qué evita `select_related`?**
   Una consulta extra por cada solicitud para traer su cliente.
4. **¿Qué pasa si llega un filtro inválido por la URL?**
   El formulario lo marca inválido y la vista ignora esos valores; no se rompe
   (`solicitudes/views_trabajador.py:30-32`).
5. **¿Cómo se busca por texto en el panel?**
   Con `q` y `__icontains` sobre nombre, correo y teléfono
   (`panel_admin/servicios.py:103-106`).
6. **¿Por qué el precio sin ofertar también aparece?**
   Porque el `Q` incluye `precio_ofertado__isnull=True`; la regla viene de la
   versión Java (`solicitudes/consultas.py:25-33`).
7. **¿Por qué generar reportes en memoria y no en disco?**
   Porque no deja archivos temporales que puedan acumularse o filtrarse; se
   devuelve directo al navegador.
8. **¿Cómo evitas que un texto se vuelva fórmula en Excel?**
   Con `texto_seguro`: si empieza por `=`, `+`, `-` o `@`, se antepone `'`.
9. **¿Cómo se protege la descarga para que no la vea otro rol?**
   Con `@rol_requerido` en la vista y, en el caso del trabajador, con el gate de
   verificación aprobada.
10. **¿Qué límite tiene el reporte?**
    `EXPORTACIONES_POR_MINUTO` (10 por defecto) y `MAX_FILAS_EXPORTACION`
    (5000 por defecto) en `config/settings.py:333-336`.
11. **¿Qué riesgo tiene no paginar la lista de disponibles?**
    Con muchos registros la consulta y la página se vuelven pesadas. Se mitigaría
    con `Paginator`.

---

## SEGURIDAD (transversal)

> Esta sección no corresponde a un número de la lista de chequeo. Se separa
> porque el hash de contraseñas, el CSRF y las sesiones aplican a todo el
> proyecto y conviene explicarlos juntos.

### a) Dónde está y cómo verlo funcionando

| Protección | Archivo y líneas | Qué hace |
|---|---|---|
| Hash de contraseña | `usuarios/models.py:62` (`set_password`) | Guarda un hash con sal, nunca la contraseña legible. |
| Verificación | `usuarios/servicios.py:28` (`check_password`) | Compara la contraseña ingresada con el hash. |
| Validación de contraseña | `config/settings.py:196-210` y `config/validadores.py:179-217` | Exige longitud, mayúscula, minúscula, número y evita claves comunes. |
| Login por correo | `usuarios/forms.py:39-66` | Formulario de login; rechaza cuentas bloqueadas. |
| Registro del intento fallido | `usuarios/views.py:78-83` y `usuarios/servicios.py:57-78` | Suma intentos y bloquea al llegar a 5. |
| Bloqueo por IP | `usuarios/views.py:65-76` y `config/settings.py:338-339` | Frena muchas fallas desde la misma conexión. |
| Gate de trabajador | `usuarios/permisos.py:16-67` | Ninguna vista de trabajador opera sin `APROBADO`. |
| Regla en servicios | `solicitudes/servicios.py:41-45` y `pagos/suscripcion.py:54-61` | Refuerzan la regla aunque alguien llame al servicio por otra vía. |
| CSRF | `config/settings.py:67` y `{% csrf_token %}` en `login.html:53`, `registro.html:51`, `anuncios/formulario.html:23` | Rechaza POST sin token válido. |
| Sesiones | `config/settings.py:65` y `:68` | Guardan la sesión y hacen que `request.user` exista. |
| Cookies seguras | `config/settings.py:121-130` | En producción: HTTPS obligatorio, cookies solo por HTTPS y HSTS. |
| Login social solo POST | `config/settings.py:176` | Evita que un enlace GET inicie sesión con Google. |

**URLs para la demo:** `/login` (público), `/perfil` (cualquier usuario
autenticado) y `/solicitudes/disponibles` (trabajador aprobado). Si un trabajador
`PENDIENTE` intenta una acción, recibe la pantalla de verificación o un redirect a
`/verificacion/reintentar` (`usuarios/permisos.py:57-61`).

### b) Explicación de 30-60 segundos

> “La contraseña nunca se guarda legible. `set_password` la convierte en un hash
> con sal; es un proceso de un solo sentido, no se puede ‘deshacer’. Para entrar,
> `check_password` compara el hash. CSRF es un token secreto que se pone en cada
> formulario POST: si un sitio externo intenta enviar datos en tu nombre, no
> conoce el token y la petición se rechaza. La sesión es una cookie con un
> identificador; el servidor recuerda quién eres. Sobre eso se suman los roles:
> `@rol_requerido` y el gate de verificación impiden que un trabajador no aprobado
> use funciones de trabajador, así haya entrado con contraseña o con Google.”

### c) Conceptos que debes saber explicar

- **Hash:** resultado irreversible de transformar un texto. Analogía: licuar una
  fruta; no puedes reconstruir la fruta desde el jugo. Django usa por defecto
  PBKDF2 con sal (no se redefine `PASSWORD_HASHERS` en `config/settings.py`).
- **Sal (salt):** valor aleatorio que se agrega antes del hash para que dos
  contraseñas iguales produzcan hashes distintos.
- **PBKDF2:** algoritmo lento a propósito; hace costoso probar millones de
  contraseñas.
- **CSRF (Cross-Site Request Forgery):** ataque donde un sitio externo intenta
  enviar un formulario en tu nombre. El token demuestra que el formulario salió de
  tu propia página.
- **Sesión:** memoria temporal del servidor asociada a una cookie. Analogía: la
  pulsera que te dan al entrar a un evento; no necesitas mostrar la entrada en
  cada puerta.
- **Cookie `HttpOnly` / `SameSite`:** defensas para que JavaScript no lea la cookie
  de sesión y para que no se envíe desde sitios externos. Django las activa por
  defecto; aquí no se desactivan.
- **`login_required`:** decorador que exige sesión iniciada
  (`usuarios/permisos.py:65`).
- **`PermissionDenied` (403):** respuesta cuando el rol no corresponde
  (`usuarios/permisos.py:48-49`).
- **Bloqueo temporal:** a los 5 intentos fallidos, la cuenta se bloquea 15
  minutos (`config/settings.py:325-326`).
- **`@require_POST`:** impide que una acción que cambia datos se ejecute por GET.
- **HTTPS/HSTS:** en producción, el tráfico va cifrado y el navegador recuerda
  usar siempre HTTPS (`config/settings.py:121-130`).

### d) Preguntas probables del instructor

1. **¿Se puede recuperar la contraseña original desde el hash?**
   No. Por eso existe “restablecer contraseña”, no “recuperar contraseña”.
2. **¿Qué es el CSRF y cómo lo evita Django?**
   Un ataque que envía peticiones en tu nombre. Django exige un token secreto en
   cada POST; sin él responde 403.
3. **¿Qué pasa después de 5 intentos fallidos?**
   La cuenta se bloquea temporalmente 15 minutos; el contador se reinicia al
   entrar bien (`usuarios/servicios.py:57-78`).
4. **¿Por qué un trabajador pendiente no puede aceptar solicitudes?**
   Porque el gate central lo impide (`usuarios/permisos.py:52-61`) y el servicio
   vuelve a validar (`solicitudes/servicios.py:41-45`). Es una defensa en dos
   capas.
5. **¿Qué diferencia hay entre autenticación y autorización?**
   Autenticación es “quién eres” (login); autorización es “qué puedes hacer”
   (roles y permisos).
6. **¿Por qué el login con Google también pasa por la verificación?**
   Porque el gate no mira el método de acceso, sino `rol` y
   `estado_verificacion` (`usuarios/permisos.py:16-21`).
7. **¿Qué protegía el `SOCIALACCOUNT_LOGIN_ON_GET=False`?**
   Evita que un simple enlace GET inicie sesión con Google; obliga a un POST con
   CSRF (`config/settings.py:176`).

---

## Lo que no se verificó en esta parte

- **Sí se verificó:** `python manage.py check` pasó sin errores y
  `python manage.py migrate --check` no reportó migraciones pendientes.
- **No se ejecutó** la suite completa de pruebas durante esta corrección; la
  última ejecución completa reportada en la conversación fue **725 tests OK**.
- No se abrieron claves ni datos personales.
- No se probó una instalación MySQL real; solo se leyó
  `config/settings.py:97-116`.
- Los números de línea son del estado actual del repositorio y pueden moverse si
  se edita el archivo.

---

# PARTE 3 — APIS E INTEGRACIONES

> **Cómo leer esta parte:** todo se basa en el código real. Las citas son
> `archivo:línea`. No se muestran claves, secretos, tokens ni datos personales:
> solo los **nombres** de las variables. Las pruebas de esta parte se ejecutaron
> con dobles de prueba (*mocks*), no con las APIs reales.

---

## 0. ¿Qué es una API y para qué la usamos?

Una **API** (Application Programming Interface) es un “contrato” para que dos
programas se hablen. Analogía: es el **mesero** de un restaurante. Tú no entras a
la cocina; pides un plato, el mesero lo lleva y te trae la respuesta. La cocina
(el otro sistema) no te muestra sus ingredientes secretos.

En Cambell usamos APIs para cuatro cosas:

| Integración | Para qué | ¿Obligatoria? |
|---|---|---|
| **Face++** | Comparar la foto del documento con la selfie del trabajador. | No: sin claves se revisa a mano. |
| **Google OAuth** | Permitir “Continuar con Google” sin crear otra contraseña. | No: el login con correo sigue funcionando. |
| **Firebase Cloud Messaging** | Enviar notificaciones push al navegador o celular. | No: la bandeja interna sigue funcionando. |
| **API de antecedentes** | Consultar antecedentes del trabajador. | No: sin URL queda pendiente para revisión manual. |

Términos que aparecen:

- **Endpoint:** la dirección concreta de la API. Ejemplo:
  `https://api-us.faceplusplus.com/facepp/v3/compare`
  (`config/settings.py:257-259`).
- **Petición (request):** lo que enviamos (datos, imágenes, token).
- **Respuesta (response):** lo que devuelve, casi siempre en **JSON** (texto con
  llaves y valores).
- **Clave/API key:** credencial secreta que identifica a Cambell ante el servicio.
  Vive en `.env`, nunca en el código ni en el navegador.
- **OAuth 2.0:** protocolo donde Google confirma tu identidad y entrega un token;
  Cambell nunca ve tu contraseña de Google.
- **Timeout:** tiempo máximo de espera. Si el servicio no responde, se corta para
  no dejar la página colgada.
- **Fallback:** plan B cuando el servicio falla. Aquí casi siempre es “revisión
  manual” o “la función opcional no hace nada”.

---

## 1. Face++ — verificación facial

### 1.1 Qué es y dónde está

**Face++** es un servicio externo de reconocimiento facial. Cambell le envía dos
imágenes —la foto del documento y la selfie— y recibe un **porcentaje de
similitud** (`confidence`, de 0 a 100).

| Pieza | Archivo y líneas |
|---|---|
| Estrategia manual (por defecto) | `usuarios/estrategias_verificacion.py:38-44` |
| Estrategia Face++ | `usuarios/estrategias_verificacion.py:47-103` |
| Selección automática | `usuarios/estrategias_verificacion.py:139-147` |
| Regla del umbral y resultado | `usuarios/verificacion_facial.py:67-113` |
| Mensaje con porcentaje y umbral | `usuarios/verificacion_facial.py:45-60` |
| Disparo al registrar trabajador | `usuarios/forms.py:298-303` |
| Disparo al reintentar verificación | `usuarios/views_verificacion.py:39-71` |
| Expediente e historial | `usuarios/models.py:512-586` |
| Cifrado de la copia del archivo | `usuarios/cifrado.py:28-42` |

### 1.2 Configuración

Se carga el `.env` en `config/settings.py:9` y se leen tres variables
(`config/settings.py:255-259`; nombres en `.env.example:58-61`):

```
FACEPP_API_KEY
FACEPP_API_SECRET
FACEPP_API_URL          # opcional; por defecto la URL oficial de Face++
```

El umbral está en `config/settings.py:246`:

```
UMBRAL_VERIFICACION_FACIAL = 75
```

Ese `75` significa: “si la similitud es **75% o más**, se aprueba; si es menor, no
se rechaza, queda **PENDIENTE** para revisión”. El valor se puede cambiar en
`.env` (`UMBRAL_VERIFICACION_FACIAL=75` en `.env.example:62`).

### 1.3 Flujo completo, paso a paso

1. El trabajador se registra y sube documento y selfie; al guardar, si tiene ambos
   archivos, se llama a `evaluar_y_registrar` (`usuarios/forms.py:298-303`).
   También se llama al reintentar la verificación
   (`usuarios/views_verificacion.py:60`).
2. `evaluar_y_registrar` verifica que existan ambos archivos
   (`usuarios/verificacion_facial.py:186-187`), elige la estrategia
   (`:189`) y llama a `evaluar_automatica` (`:190-195`).
3. `estrategia_actual` mira si `FACEPP_API_KEY` y `FACEPP_API_SECRET` están
   definidos (`usuarios/estrategias_verificacion.py:139-147`):
   - si están, usa `VerificacionFacePlusPlus`;
   - si no, usa `VerificacionManual`, que devuelve `-1` (`:43-44`).
4. La estrategia Face++ arma una petición **multipart** (como un formulario con
   archivos) con las dos imágenes y las claves
   (`usuarios/estrategias_verificacion.py:89-103` y `:106-136`).
5. Envía un `POST` a la URL configurada con **timeout de 20 segundos**
   (`usuarios/estrategias_verificacion.py:95-103`).
6. Lee el JSON y toma `confidence` (`:80-87`). Si no viene, devuelve `-1`.
7. `evaluar_automatica` decide (`usuarios/verificacion_facial.py:94-113`):
   - `confianza >= 75` → **APROBADO** (`:96-99`);
   - `confianza < 0` → **PENDIENTE** porque el servicio no respondió (`:101-106`);
   - `0 <= confianza < 75` → **PENDIENTE** con el motivo y el porcentaje
     (`:108-112`).
8. `evaluar_y_registrar` guarda el estado en el usuario (`:197-199`), registra una
   copia cifrada de los archivos (`:201-206`) y crea un expediente `Verificacion`
   con el porcentaje, el origen y el motivo (`:208-225`).
9. La pantalla muestra el mensaje: “Similitud facial: X% (umbral: 75%)…”
   (`usuarios/verificacion_facial.py:55-60`).

> **Detalle importante:** el sistema **nunca rechaza automáticamente** por baja
> similitud. Solo aprueba si supera el umbral; en los demás casos deja
> `PENDIENTE` para que un administrador decida. Eso está en
> `usuarios/verificacion_facial.py:94-113`.

### 1.4 Qué pasa si Face++ falla y por qué es seguro

| Falla | Qué hace el código | Resultado |
|---|---|---|
| Error HTTP (401, 403, 500…) | Lo captura y registra el mensaje, sin claves (`estrategias_verificacion.py:60-74`) | `-1` → PENDIENTE |
| No hay red o no responde | Captura `URLError`/`OSError` (`:75-78`) | `-1` → PENDIENTE |
| Responde sin `confidence` | Revisa `error_message` y devuelve `-1` (`:80-87`) | `-1` → PENDIENTE |
| No hay claves configuradas | Usa la estrategia manual (`:139-147`) | PENDIENTE |
| URL mal escrita | `validar_url_externa` solo acepta `http`/`https` (`config/urls_externas.py:12-19`) | Error controlado, no lee archivos locales |
| Similitud baja | No rechaza; deja pendiente (`verificacion_facial.py:108-112`) | PENDIENTE |

Razones del diseño seguro:

- **La API es opcional:** sin claves, el proyecto funciona igual y revisa a mano.
- **No se pierde el intento:** si Face++ falla, el trabajador no queda rechazado;
  queda pendiente y puede reintentar o esperar revisión.
- **La decisión es explicable:** se guarda el porcentaje y el umbral, no solo un
  “sí/no”. El expediente `Verificacion` conserva el historial
  (`usuarios/models.py:512-586`).
- **Los archivos se guardan cifrados:** se crea una copia AES-GCM
  (`usuarios/verificacion_facial.py:117-155`; `usuarios/cifrado.py:28-42`).
- **No se exponen secretos:** las claves viven en `.env`; los mensajes de error no
  las incluyen (`usuarios/estrategias_verificacion.py:68-73`).

### 1.5 Cómo demostrarlo

1. **Sin claves (modo seguro):**
   ```
   python manage.py probar_apis
   ```
   Debe decir “Sin credenciales. Se usa la revisión manual.”
   (`usuarios/management/commands/probar_apis.py:39-43`).
2. **Con claves y dos imágenes:**
   ```
   python manage.py probar_apis --documento ruta/documento.jpg --selfie ruta/selfie.jpg
   ```
   Muestra “Comparación correcta. Confianza: X %” sin revelar claves
   (`probar_apis.py:52-69`).
3. **En la interfaz:** registra un trabajador con documento y selfie; el mensaje
   muestra la similitud y el umbral (`usuarios/verificacion_facial.py:55-60`). Si
   queda pendiente, el administrador lo ve en `/admin/verificaciones`
   (`panel_admin/urls.py:10-13`).
4. **Pruebas automáticas:** `python manage.py test usuarios.test_verificacion_facial`
   y `python manage.py test usuarios.test_apis`.

### 1.6 Conceptos y preguntas probables

- **Patrón Strategy:** elegir un algoritmo entre varios sin cambiar quien lo usa.
  Aquí: `VerificacionFacePlusPlus` o `VerificacionManual`
  (`usuarios/estrategias_verificacion.py:28-47`).
- **Multipart:** formato de petición para enviar archivos, como un formulario con
  fotos (`:106-136`).
- **Umbral:** valor mínimo para aprobar. Si baja, no se rechaza: se revisa.
- **`confidence`:** porcentaje de similitud que devuelve Face++.

**Preguntas:**
1. *¿Qué pasa si Face++ está caído?* El intento queda `PENDIENTE`; no se rechaza.
2. *¿Por qué no se rechaza automáticamente?* Porque un falso negativo dejaría por
   fuera a un trabajador legítimo; un humano revisa.
3. *¿Dónde están las claves?* En `.env`, cargadas por `settings.py:9`; nunca en el
   navegador ni en el repositorio.
4. *¿Qué significa el 75?* Es el umbral: 75% o más aprueba; menos, queda en
   revisión.
5. *¿Se guarda la foto original?* Se guarda una copia cifrada para el expediente
   (`verificacion_facial.py:117-155`).

---

## 2. Google OAuth con django-allauth

### 2.1 Qué es y dónde está

**OAuth 2.0** es un protocolo de autorización: tú le dices a Google “confirma quién
soy ante Cambell”, y Google devuelve un token. Cambell **no recibe tu contraseña**
de Google. **django-allauth** es la librería que implementa ese baile
(`requirements.txt:16`).

| Pieza | Archivo y líneas |
|---|---|
| Configuración de allauth | `config/settings.py:150-189` |
| Rutas `/accounts/` | `config/urls.py:19-20` |
| Adaptador de cuenta | `usuarios/adaptadores.py:41-48` |
| Adaptador social (vínculo/reglas) | `usuarios/adaptadores.py:51-119` |
| Formulario de rol | `usuarios/forms.py:307-400` |
| Roles permitidos | `usuarios/forms.py:31-36` |
| Botón en login | `templates/usuarios/login.html:69-84` |
| Botón en registro | `templates/usuarios/registro.html:24-36` |
| Pantalla de confirmación | `templates/socialaccount/login.html:20-23` |
| Pantalla de elección de rol | `templates/socialaccount/signup.html:29-63` |
| Destino por rol | `usuarios/destinos.py:16-25` |
| Destino seguro (trabajador) | `usuarios/adaptadores.py:26-33` |

### 2.2 Configuración

Nombres de variables (sin valores) en `.env.example:25-26` y lectura en
`config/settings.py:153-154`:

```
GOOGLE_CLIENT_ID
GOOGLE_CLIENT_SECRET
```

Si falta cualquiera de las dos, el botón **no se muestra**
(`usuarios/views.py:60-62` para login y `:135-137` para registro). Además:

- `SITE_ID = 1` (`config/settings.py:156`).
- Backends de autenticación (`:158-161`).
- El modelo usa `correo`, no `email` ni `username` (`:163-167`).
- `SOCIALACCOUNT_AUTO_SIGNUP = False` (`:173`): obliga a elegir rol.
- Adaptadores propios (`:169` y `:177`).
- Proveedor Google y permisos `profile` y `email` (`:179-189`).
- `SOCIALACCOUNT_LOGIN_ON_GET = False` (`:176`): el inicio de sesión social solo
  se acepta por **POST** con CSRF.

> **Configuración externa:** en Google Cloud Console debe estar registrada la URI
> de callback. En desarrollo es
> `http://127.0.0.1:8000/accounts/google/login/callback/`; se verificó en la
> ejecución anterior que el POST redirige a Google con esa `redirect_uri`. Esa
> consola no vive en el código, por eso no tiene cita de archivo.

### 2.3 Flujo completo, paso a paso

1. **Botón:** solo aparece si las dos variables están definidas
   (`usuarios/views.py:60-62`, `:135-137`). Es un formulario POST con
   `{% csrf_token %}` a `{% url 'google_login' %}`
   (`templates/usuarios/login.html:72-73`).
2. **Salida hacia Google:** `config/urls.py:19-20` incluye `allauth.urls`; el
   proveedor redirige a la pantalla de consentimiento de Google.
3. **Regreso (callback):** Google devuelve el control a
   `/accounts/google/login/callback/`. Allauth valida la respuesta y arma un
   `sociallogin` con las direcciones de correo.
4. **`pre_social_login`** (`usuarios/adaptadores.py:58-103`) aplica las reglas:
   - busca un correo **verificado** por Google (`:59-66`);
   - si la cuenta de Google ya estaba vinculada, revisa bloqueos y entra
     (`:68-74`);
   - si Google no verificó el correo, rechaza (`:76-80`);
   - si ya existe una cuenta Cambell con ese correo, la **vincula** sin duplicar
     (`:82-97`), pero solo después de comprobar que no es administrador ni está
     bloqueada (`:105-119`);
   - si no existe, deja que se cree una cuenta nueva (`:83-85`).
5. **Elección de rol:** se muestra `SocialSignupForm`
   (`usuarios/forms.py:307-400`; template `socialaccount/signup.html:29-63`). El
   correo viene bloqueado desde Google (`forms.py:342-347`) y el rol solo puede
   ser Cliente, Trabajador o Aliado (`:323-330`, `:352-358`). **Administrador no
   aparece ni se acepta.**
6. **Guardado:** `custom_signup` (`forms.py:380-400`) asigna nombre, rol,
   consentimientos y estado:
   - Trabajador → `PENDIENTE` (`:386-387`);
   - Cliente y Aliado → `APROBADO` (`:388-389`);
   - contraseña local inutilizable (`:390`), porque la cuenta es social.
7. **Redirección:** `destino_seguro` (`adaptadores.py:26-33`) manda al trabajador
   no aprobado a `/verificacion/reintentar`; los demás van a su destino por rol
   (`usuarios/destinos.py:16-25`).

### 2.4 Qué pasa si Google falla y por qué es seguro

| Situación | Comportamiento | Cita |
|---|---|---|
| Faltan las claves | El botón no se muestra; el login normal sigue. | `usuarios/views.py:60-62`, `:135-137` |
| Google no verifica el correo | Rechaza y vuelve al login con mensaje. | `adaptadores.py:76-80` |
| Ya existe una cuenta con ese correo | La vincula, sin duplicar y sin borrar la contraseña local. | `adaptadores.py:82-103` |
| La cuenta es administradora | Rechaza: el admin solo entra con correo y contraseña. | `adaptadores.py:87-91`, `:105-111` |
| La cuenta está bloqueada | Rechaza con mensaje. | `adaptadores.py:112-114` |
| Bloqueo temporal por intentos | Rechaza con los minutos restantes. | `adaptadores.py:114-119` |
| El usuario cancela en Google | Allauth muestra el error y no crea sesión. | Flujo estándar de allauth |
| Nuevo trabajador | Queda `PENDIENTE` y va a verificación. | `forms.py:386-387`, `adaptadores.py:26-33` |

Razones del diseño seguro:

- **No se vincula por correo “a ciegas”:** solo si Google marca el correo como
  verificado (`adaptadores.py:59-66`). Eso evita que alguien cree una cuenta con
  tu correo y entre a tu cuenta.
- **No se duplica:** primero se busca por `correo__iexact` (`:82`).
- **No se crea administrador:** el rol está limitado en el formulario
  (`forms.py:352-358`) y hay prueba explícita
  (`usuarios/test_google_oauth.py:88-103`).
- **La verificación biométrica no se salta:** el destino del trabajador pendiente
  es la verificación (`adaptadores.py:26-33`), y el gate central lo bloquea en
  cualquier vista de trabajador (`usuarios/permisos.py:52-61`).
- **CSRF y POST:** el botón es un formulario POST con token
  (`login.html:72-73`) y `SOCIALACCOUNT_LOGIN_ON_GET=False`
  (`settings.py:176`).

### 2.5 Cómo demostrarlo

1. Abre `http://127.0.0.1:8000/login` o `/registro`: si las claves están
   definidas, aparece “Continuar con Google”; si no, no aparece.
2. Haz clic: el navegador sale a Google y regresa al callback. En el primer
   ingreso, aparece la pantalla de elección de rol.
3. Elige **Trabajador** y confirma: debe quedar `PENDIENTE` y llevar a
   `/verificacion/reintentar` (`usuarios/test_google_oauth.py:62-70`).
4. Elige **Cliente**: debe quedar `APROBADO` y llevar a `/solicitudes/nueva`
   (`test_google_oauth.py:72-78`).
5. Pruebas automáticas: `python manage.py test usuarios.test_google_oauth`
   (17 pruebas).

### 2.6 Conceptos y preguntas probables

- **OAuth 2.0:** “permiso delegado”. Google confirma tu identidad; Cambell recibe
  un token, no tu contraseña.
- **Proveedor:** el servicio externo (Google).
- **Callback:** URL a la que Google devuelve la respuesta.
- **Vinculación:** unir una cuenta social con una cuenta local existente.
- **Token:** credencial temporal que prueba que Google autorizó el acceso.

**Preguntas:**
1. *¿Cambell ve la contraseña de Google?* No; OAuth solo comparte identidad y
   correo verificado.
2. *¿Qué pasa si ya tengo cuenta con ese correo?* Se vincula, no se duplica
   (`adaptadores.py:82-103`).
3. *¿Por qué un administrador no entra por Google?* Porque el rol no se ofrece y
   el adaptador lo rechaza (`adaptadores.py:87-91`).
4. *¿Por qué un trabajador de Google queda pendiente?* Porque la verificación
   biométrica es obligatoria sin importar el método de acceso
   (`forms.py:386-387`).
5. *¿Qué pasa si no configuro las claves?* El botón se oculta y todo lo demás
   sigue funcionando (`usuarios/views.py:60-62`).
6. *¿Por qué el botón es POST y no un enlace?* Para exigir CSRF y evitar que un
   enlace externo inicie sesión (`settings.py:176`).

---

## 3. Firebase Cloud Messaging (notificaciones push)

### 3.1 Qué es y dónde está

**Firebase Cloud Messaging (FCM)** es el servicio de Google que entrega
notificaciones push a un navegador o celular. Cambell guarda una **notificación
interna** en la base y, si FCM está configurado, además intenta enviarla al
dispositivo.

| Pieza | Archivo y líneas |
|---|---|
| Configuración | `config/settings.py:292-311` |
| Servicio de envío | `mensajeria/push.py:1-177` |
| Modelo del token | `mensajeria/models.py:47-57` |
| Creación de notificación + push | `mensajeria/servicios.py:37-55` |
| Endpoint para registrar token | `mensajeria/views.py:99-110` |
| Endpoint para desactivar | `mensajeria/views.py:113-117` |
| Service worker | `mensajeria/views.py:119-135` y `templates/mensajeria/firebase-messaging-sw.js:1-47` |
| Botón y JavaScript | `templates/mensajeria/notificaciones.html:134-212` |
| Rutas | `mensajeria/urls.py:20-23` |

### 3.2 Configuración

Nombres en `.env.example:96-110` y lectura en `config/settings.py:292-311`:

```
FCM_HABILITADO=False          # por defecto, apagado
FCM_CREDENCIALES=...          # ruta al JSON de la cuenta de servicio
FCM_VAPID_PUBLIC_KEY=...
FIREBASE_API_KEY=...
FIREBASE_AUTH_DOMAIN=...
FIREBASE_PROJECT_ID=...
FIREBASE_STORAGE_BUCKET=...
FIREBASE_MESSAGING_SENDER_ID=...
FIREBASE_APP_ID=...
MAX_TOKENS_PUSH_POR_USUARIO=10
```

- El backend usa el JSON de la cuenta de servicio
  (`config/settings.py:296`, `:301-303`). Ese archivo es **secreto** y no se
  muestra.
- El navegador usa la configuración pública de la app Web
  (`config/settings.py:301-311`); esa `apiKey` web **no** es la credencial
  privada.
- El paquete `firebase-admin` está en `requirements.txt:18`.

### 3.3 Flujo completo, paso a paso

**Lado servidor (cuando ocurre un evento):**

1. Algo crea una notificación: un mensaje, una solicitud asignada, un pago, etc.
   La función central es `crear_notificacion`
   (`mensajeria/servicios.py:37-55`). Se usa, por ejemplo, en
   `solicitudes/observadores.py:53`, `:60`, `:77`, `pagos/suscripcion.py:96` y
   `tareas/trabajos.py:68`.
2. Primero guarda la notificación en la base (`servicios.py:42-47`). **Eso siempre
   funciona**, aunque FCM esté apagado.
3. Luego intenta el push (`servicios.py:48-54`). Si falla, el `try/except` evita
   que se rompa la notificación interna.
4. `enviar_push` comprueba si FCM está habilitado (`push.py:37-39`) y si la app se
   puede inicializar (`:49-77`).
5. Busca todos los tokens del usuario (`:106`) y envía a cada dispositivo
   (`:111-117`). Si un token falla, lo registra y sigue con los demás
   (`:118-125`).

**Lado navegador (cuando el usuario activa el push):**

1. En `/notificaciones`, la vista solo muestra el botón si hay VAPID y la
   configuración web está completa (`mensajeria/views.py:65-68`;
   `push.py:42-46`).
2. El JavaScript registra el **service worker** en
   `/firebase-messaging-sw.js` (`templates/mensajeria/notificaciones.html:170`).
3. Pide permiso de notificaciones (`:172`) y obtiene un **token** de Firebase
   (`:176-180`).
4. Envía el token por `POST` a `/notificaciones/push/registrar` con CSRF
   (`:183-190`).
5. La vista valida el token (`mensajeria/views.py:101-105`), lo guarda
   (`push.py:141-168`) y responde JSON con el total de dispositivos (`:107-108`).
6. El service worker recibe los mensajes en segundo plano y muestra la
   notificación (`templates/mensajeria/firebase-messaging-sw.js:15-27`); al hacer
   clic, abre la solicitud o la bandeja (`:30-47`).

### 3.4 Qué pasa si Firebase falla y por qué es seguro

| Falla | Comportamiento | Cita |
|---|---|---|
| `FCM_HABILITADO=False` (por defecto) | No llama a nadie; la bandeja interna sigue. | `push.py:37-39`, `:99-102` |
| Falta `firebase-admin` | Avisa en el log y no envía. | `push.py:55-63` |
| Credenciales malas o incompletas | No inicializa y no envía. | `push.py:65-77` |
| Un token está vencido | Lo registra y sigue con los demás; no rompe la notificación. | `push.py:118-125` |
| Falla todo el envío | La notificación ya quedó guardada en la base. | `servicios.py:42-54` |
| Token inválido o vacío | No se guarda; responde error 400. | `views.py:102-105`, `push.py:133-138` |
| Se supera el máximo de tokens | Borra el más viejo y conserva el nuevo. | `push.py:155-168` |

Razones del diseño seguro:

- **Opcional de verdad:** sin Firebase, el sitio y la bandeja funcionan.
- **La notificación interna es la fuente de verdad:** el push es un extra.
- **Nunca se escribe el token en el log:** es una credencial
  (`push.py:119-125`; prueba en `mensajeria/test_push.py:135-150`).
- **Un token pertenece a un solo usuario:** si otra cuenta lo registra, se elimina
  de la anterior (`push.py:147-151`).
- **Límite por cuenta:** máximo 10 tokens (`settings.py:299`).
- **CSRF y sesión:** los endpoints exigen POST y login
  (`mensajeria/views.py:97-98`, `:111-112`).

### 3.5 Cómo demostrarlo

1. Abre `/notificaciones` con sesión. Si FCM no está configurado, **no** aparece
   el botón de activar; si está configurado, aparece y pide permiso.
2. Activa el push y revisa que el navegador registre el service worker; el estado
   debe decir “Notificaciones activadas en este navegador”
   (`notificaciones.html:202`).
3. Genera una notificación (por ejemplo, un mensaje en una solicitud) y observa la
   bandeja; el push llega si el navegador lo permite.
4. Pruebas: `python manage.py test mensajeria.test_push`.
5. Diagnóstico: `python manage.py probar_apis` informa si FCM está habilitado,
   si falta el JSON o si Google rechazó las credenciales
   (`probar_apis.py:107-140`). **No muestra el contenido del JSON.**

### 3.6 Conceptos y preguntas probables

- **Push:** notificación que llega aunque la pestaña esté cerrada.
- **Service worker:** pequeño programa que el navegador ejecuta en segundo plano
  (`firebase-messaging-sw.js:1-47`).
- **Token FCM:** identificador del dispositivo; es una credencial.
- **VAPID:** clave pública que autoriza al navegador a pedir el token.
- **Cuenta de servicio:** credencial privada del backend para enviar por FCM.

**Preguntas:**
1. *¿Qué pasa si Firebase no está configurado?* La bandeja interna funciona; no se
   envía push (`push.py:37-39`).
2. *¿Por qué no se cae la notificación si FCM falla?* Porque primero se guarda en
   la base y el envío está en un `try/except` (`servicios.py:42-54`).
3. *¿Dónde se guarda el token?* En `DispositivoNotificacion`
   (`mensajeria/models.py:47-57`).
4. *¿Un token puede estar en dos cuentas?* No; al registrarlo se elimina de la
   otra (`push.py:147-151`).
5. *¿Se muestra el token en los logs?* No (`push.py:119-125`).

---

## 4. API de antecedentes

### 4.1 Qué es y dónde está

Es un servicio externo que recibe documento y nombre y devuelve un resultado de
antecedentes. Cambell lo consulta al reintentar la verificación. Es **opcional**:
sin URL, deja el resultado en `PENDIENTE`.

| Pieza | Archivo y líneas |
|---|---|
| Configuración | `config/settings.py:281-285` |
| Consulta HTTP | `usuarios/antecedentes.py:32-57` |
| Registro tolerante a fallos | `usuarios/antecedentes.py:60-94` |
| Disparo en el reintento | `usuarios/views_verificacion.py:60-63` |
| Simulador local | `usuarios/management/commands/simular_antecedentes.py:1-76` |

### 4.2 Configuración

Nombres en `.env.example:88-90` y lectura en `config/settings.py:284-285`:

```
ANTECEDENTES_API_URL=
ANTECEDENTES_TIEMPO_LIMITE_MS=5000
```

Si la URL está vacía, **no se hace ninguna conexión externa**
(`usuarios/antecedentes.py:67-76`).

### 4.3 Flujo completo, paso a paso

1. El trabajador reintenta la verificación
   (`usuarios/views_verificacion.py:39-63`).
2. Después de evaluar el rostro, se llama a `consultar_y_registrar`
   (`views_verificacion.py:63`).
3. Si no hay URL, guarda un JSON con estado `PENDIENTE` y detalle “API no
   configurada” (`antecedentes.py:67-76`).
4. Si hay URL, `consultar_api` valida que sea `http`/`https`
   (`antecedentes.py:38`), arma un `POST` con documento y nombre (`:40-49`) y usa
   el timeout configurado (`:50-52`).
5. Guarda la respuesta como texto JSON en `Usuario.antecedentes`, recortada a
   2000 caracteres, y la fecha de consulta (`:92-94`; límite en `:22`).

### 4.4 Qué pasa si la API falla y por qué es seguro

- **Cualquier error** (timeout, DNS, HTTP 4xx/5xx, respuesta vacía) se captura con
  `except Exception` y se guarda como `PENDIENTE` con el detalle
  (`usuarios/antecedentes.py:78-90`).
- **Nunca lanza una excepción hacia la vista** (`:63-64`), así que el reintento de
  verificación no se rompe.
- **No se inventa un resultado:** se deja claro que la API no respondió
  (`:82-90`).
- **La URL se valida:** evita que una variable mal escrita abra archivos locales
  (`config/urls_externas.py:12-19`).
- **Timeout:** 5 segundos por defecto (`settings.py:285`), para no colgar la
  página.

### 4.5 Cómo demostrarlo

1. Levanta el simulador local:
   ```
   python manage.py simular_antecedentes
   ```
   Queda en `http://127.0.0.1:9080/antecedentes/api/consulta` y responde
   “LIMPIO” (`simular_antecedentes.py:6-8`, `:43-48`).
2. Configura `ANTECEDENTES_API_URL` con esa URL y reinicia el servidor.
3. Reintenta la verificación como trabajador; el resultado queda guardado.
4. Diagnóstico: `python manage.py probar_apis` (sección “Antecedentes”) informa si
   hay URL y si respondió (`probar_apis.py:82-104`).
5. Pruebas: `python manage.py test usuarios.test_apis`.

### 4.6 Conceptos y preguntas probables

- **Antecedentes:** consulta de historial legal/laboral de una persona.
- **Timeout:** máximo de espera; aquí 5 s.
- **JSON:** formato de texto con pares clave-valor.
- **Fail-safe:** ante la duda, no se aprueba ni se rechaza; queda pendiente.

**Preguntas:**
1. *¿La consulta es obligatoria?* No; sin URL queda pendiente
   (`antecedentes.py:67-76`).
2. *¿Qué pasa si el servicio responde 500?* Se captura y queda `PENDIENTE`
   (`:80-90`).
3. *¿Se guarda el resultado?* Sí, como JSON en `Usuario.antecedentes`
   (`:92-94`).
4. *¿Por qué validar la URL?* Para evitar que una URL maliciosa lea archivos
   locales (`config/urls_externas.py:1-19`).

---

## 5. Otras integraciones y enlaces externos

| Servicio | Uso | Dónde |
|---|---|---|
| **Correo SMTP** | Enviar el enlace de recuperación de contraseña. Si no hay credenciales, usa la consola (modo desarrollo). | `config/settings.py:231-239`; `usuarios/servicios.py:164` |
| **Leaflet + OpenStreetMap** | Mostrar mapas de cobertura. No usa clave de API. | `static/lib/leaflet/leaflet.js:2` |
| **WhatsApp** | Enlace de contacto; no hay integración de servidor. | `templates/index.html:105` |
| **Waze** | Enlace para abrir una ruta; no hay integración de servidor. | `templates/solicitudes/mis_trabajos.html:118` |

No se encontraron otras APIs de pago ni llamadas HTTP salientes en el código
revisado. Las únicas llamadas de servidor a servicios externos son Face++,
antecedentes y FCM.

---

## 6. Medidas comunes a todas las integraciones

1. **Configuración por entorno:** `.env` se carga una sola vez en
   `config/settings.py:9`; las claves no se escriben en el código.
2. **Servicios opcionales:** si falta la configuración, el sitio sigue. Face++ →
   manual; Google → se oculta el botón; FCM → no envía; antecedentes → pendiente.
3. **Timeout:** Face++ 20 s (`estrategias_verificacion.py:102`); antecedentes 5 s
   (`settings.py:285`).
4. **Validación de URL externa:** solo `http`/`https` con host
   (`config/urls_externas.py:12-19`).
5. **Errores controlados:** se registran sin claves ni tokens y se devuelve un
   plan B (`estrategias_verificacion.py:68-78`; `push.py:119-125`).
6. **Cifrado de archivos sensibles:** AES-GCM (`usuarios/cifrado.py:28-42`).
7. **CSRF en formularios y endpoints:** tokens en plantillas y `@require_POST`
   (`config/settings.py:67`; `mensajeria/views.py:97`, `:111`).

---

## 7. Resumen para la sustentación

| Integración | Cómo la demuestro | Qué digo si falla |
|---|---|---|
| Face++ | Registrar trabajador con documento y selfie; ver el mensaje con porcentaje y umbral; `probar_apis`. | “Queda pendiente para revisión manual; no se rechaza.” |
| Google | `/login` → “Continuar con Google” → elegir rol; `test_google_oauth`. | “Se oculta el botón o se rechaza el acceso; el login normal sigue.” |
| FCM | `/notificaciones` → activar push; `test_push`. | “La notificación interna se guarda igual; el push es opcional.” |
| Antecedentes | `simular_antecedentes` + reintento de verificación; `probar_apis`. | “Queda pendiente; no se rompe el flujo.” |

**Pruebas ejecutadas para esta parte:** los módulos
`usuarios.test_verificacion_facial`, `usuarios.test_apis`,
`mensajeria.test_push` y `usuarios.test_google_oauth` dieron **66 tests OK**.
No se hicieron llamadas reales a Face++, Google ni Firebase: las pruebas usan
dobles (*mocks*), y no se mostraron claves.

**No verificado en esta parte:**
- No se probó una cuenta real de Google Cloud ni una campaña real de FCM.
- No se llamó a Face++ con imágenes reales en esta revisión.
- No se levantó el simulador de antecedentes en esta revisión.
- La URI de callback de Google en la consola externa se verificó en la ejecución
  anterior, no dentro de este documento.

# PARTE 4 — INTELIGENCIA ARTIFICIAL Y RECOMENDACIÓN

> **Aclaración importante:** la “IA” de Cambell es **aprendizaje automático local**
> con `scikit-learn`. No es un modelo generativo, no es ChatGPT y no llama a
> ningún servicio pago de IA. Face++ (Parte 3) es otra cosa: visión artificial
> externa para comparar rostros.
>
> La IA tiene dos piezas independientes:
>
> | Pieza | Qué hace | Dónde está |
> |---|---|---|
> | Clasificador de urgencia | Lee la descripción y estima `BAJA`, `MEDIA` o `ALTA`, con confianza y resumen. | `recomendacion/clasificador.py` |
> | Motor de recomendación | Descarta trabajadores incompatibles, los puntúa de 0 a 100 y guarda el top 3. | `recomendacion/motor.py` |
>
> **Cómo leer:** igual que las partes anteriores: (a) dónde está, (b) explicación
> de 30-60 segundos, (c) conceptos, (d) preguntas probables y (e) límites reales.

---

## 1. Clasificador de urgencia

### a) Dónde está y cómo funciona

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| Corpus inicial | `recomendacion/clasificador.py:24-55` | 30 ejemplos escritos a mano, 10 por cada nivel (`ALTA`, `MEDIA`, `BAJA`). |
| Palabras de respaldo | `recomendacion/clasificador.py:58-66` y `:190-197` | Si no hay modelo, decide por palabras clave; si no hay pistas, devuelve `MEDIA` con 55 %. |
| Entrenamiento | `recomendacion/clasificador.py:119-163` | Une el corpus con solicitudes reales y entrena el modelo. |
| Algoritmo | `recomendacion/clasificador.py:135-140` | `TfidfVectorizer` + `LogisticRegression` dentro de un `Pipeline`. |
| Guardado | `recomendacion/clasificador.py:141-151` | Guarda el modelo con `joblib` y escribe su firma `.sha256`. |
| Firma de seguridad | `recomendacion/clasificador.py:79-86` y `:89-105` | Verifica con HMAC que el archivo no fue alterado antes de cargarlo. |
| Caché en memoria | `recomendacion/clasificador.py:168-186` | Carga el modelo una sola vez por proceso. |
| Clasificar | `recomendacion/clasificador.py:200-214` | Devuelve `(urgencia, confianza)`; la confianza es la probabilidad más alta × 100. |
| Resumen | `recomendacion/clasificador.py:217-226` | Recorta la descripción a 160 caracteres; no genera texto nuevo. |
| Analizar y guardar | `recomendacion/clasificador.py:228-237` | Escribe `urgencia`, `confianza_ia` y `resumen_ia` en la solicitud. |
| Campos en el modelo | `solicitudes/models.py:106-110` y `:167-169` | Define los tres niveles y los tres campos que se guardan. |
| Integración al crear | `solicitudes/servicios.py:59-66` | Al crear una solicitud se clasifica; si falla, se registra y la solicitud igual queda creada. |
| Comando de entrenamiento | `recomendacion/management/commands/entrenar_clasificador.py:16-54` | Entrena y, con `--probar`, clasifica tres textos de ejemplo. |

**Flujo real cuando el cliente crea una solicitud:**

1. Se guarda la solicitud (`solicitudes/servicios.py:56`).
2. Se notifica a los trabajadores (`:57`).
3. Dentro de un `try`, se importa el motor y se llama `analizar_y_recomendar` (`:61-64`).
4. Si el motor falla, `logger.exception` lo registra y **no se cae la creación** (`:65-66`).

### b) Explicación de 30-60 segundos

> “El clasificador es como un filtro de correo: aprende de ejemplos ya
> etiquetados. Convierte cada descripción en números usando TF-IDF, que da más
> peso a las palabras importantes, y una regresión logística calcula la
> probabilidad de cada nivel. Devuelve la más alta como urgencia y su
> probabilidad como confianza. El modelo se guarda en un archivo firmado para
> que nadie lo reemplace con código malicioso. Si el archivo no existe o la
> firma no coincide, el sistema no se cae: usa reglas por palabras clave.”

### c) Conceptos que debes saber explicar

- **Aprendizaje supervisado:** se le muestran ejemplos con la respuesta correcta
  (etiqueta) y aprende la relación. Aquí: texto → urgencia.
- **Etiqueta (`label`):** la respuesta correcta del ejemplo. En el corpus,
  `Urgencia.ALTA`, `MEDIA` o `BAJA` (`clasificador.py:25-55`).
- **Corpus:** conjunto de ejemplos para entrenar. El inicial tiene 30 frases
  (`:24-55`); se completa con solicitudes reales (`:108-117`).
- **TF-IDF:** técnica que convierte texto en números. *TF* mide cuánto aparece una
  palabra en el texto; *IDF* baja el peso de palabras comunes como “de” o “la”.
  Analogía: al resumir una noticia, las palabras repetidas en todos los artículos
  no ayudan a distinguirla.
- **N-grama:** secuencia de 1 o 2 palabras. `ngram_range=(1, 2)` permite reconocer
  “corto circuito” y no solo “corto” (`:137`).
- **Regresión logística:** modelo que estima probabilidades para clases. No es
  una “red neuronal”; es matemática más simple y fácil de explicar.
- **`Pipeline`:** encadena pasos. Primero TF-IDF, luego el clasificador; se
  entrenan y se usan juntos (`:135-140`).
- **Confianza:** probabilidad de la clase ganadora, en porcentaje
  (`:212-214`). No es una garantía; es lo que el modelo cree.
- **Modelo:** archivo con los números aprendidos. Se crea al entrenar y se lee
  al clasificar.
- **`joblib` y `pickle`:** formato cómodo para guardar modelos, pero `pickle`
  puede ejecutar código al cargar. Por eso el archivo lleva una **firma HMAC**
  (`:79-86`) y no se carga si no coincide (`:89-105`).
- **HMAC:** código de verificación que usa una clave secreta. Si alguien cambia
  un byte del modelo, la firma deja de coincidir.
- **Respaldo (*fallback*):** plan B cuando no hay modelo. Aquí son reglas por
  palabras (`:190-197`).
- **Entrenamiento vs. inferencia:** entrenar es aprender y guardar; inferir es
  usar el modelo para clasificar una solicitud nueva.
- **Resumen extractivo:** recortar el texto existente, no inventar uno nuevo
  (`:217-226`).

### d) Preguntas probables del instructor

1. **¿Dónde se entrena el modelo?**
   Con `python manage.py entrenar_clasificador`; la lógica está en
   `clasificador.py:119-163`.
2. **¿Con qué datos entrena?**
   Con 30 ejemplos iniciales y las solicitudes que ya tienen descripción y
   urgencia (`:108-117`). Con `--sin-base-de-datos`, solo usa el corpus.
3. **¿Qué pasa si no existe el modelo?**
   Usa reglas por palabras clave (`:200-206`); el proyecto funciona recién
   instalado.
4. **¿Qué pasa si alguien reemplaza el archivo del modelo?**
   La firma HMAC no coincide y el modelo se ignora (`:89-105`). Es una defensa
   contra ejecución de código por `pickle`.
5. **¿La confianza es una probabilidad real?**
   Es la probabilidad que asigna el modelo a la clase ganadora
   (`:211-213`); sirve como referencia, no como certeza.
6. **¿El resumen lo escribe una IA generativa?**
   No. `resumir` recorta la descripción a 160 caracteres (`:217-226`).
7. **¿Se reentrena solo con cada solicitud nueva?**
   No. Hay que ejecutar el comando; así el entrenamiento no frena la creación de
   solicitudes.
8. **¿Qué pasa si el clasificador falla al crear la solicitud?**
   Se captura la excepción, se registra y la solicitud queda creada
   (`solicitudes/servicios.py:61-66`).
9. **¿Por qué recorta el texto?**
   Para que una descripción gigante no consuma CPU ni memoria
   (`clasificador.py:203-204`).
10. **¿Diferencia entre reglas y modelo?**
    Las reglas son fijas y transparentes; el modelo aprende pesos de los
    ejemplos. El respaldo existe para que el sistema nunca dependa de un archivo.

---

## 2. Motor de recomendación

### a) Dónde está y cómo funciona

El motor trabaja en tres pasos: **descarta, puntúa y ordena**.

#### Paso 1 — Descarte por compatibilidad

| Regla | Archivo y líneas | Qué exige |
|---|---|---|
| Solo trabajadores aprobados | `usuarios/cobertura.py:107-118` | Rol `TRABAJADOR`, verificación `APROBADO` y cuenta no bloqueada. |
| Disponible y en horario | `usuarios/cobertura.py:85-92` | `disponible=True` y un bloque de horario activo que cubra el momento. |
| Especialidad | `usuarios/cobertura.py:94-96` | Si el trabajador definió especialidades, la solicitud debe ser de una. |
| Zona o radio | `usuarios/cobertura.py:98-102` | Debe cubrir la localidad o estar dentro del radio. |
| Cálculo del radio | `usuarios/cobertura.py:73-81` | Compara coordenadas con Haversine. |
| Fórmula Haversine | `usuarios/cobertura.py:24-34` | Distancia en kilómetros entre dos coordenadas. |
| Orden por cercanía | `usuarios/cobertura.py:148-152` | Devuelve primero a los más cercanos. |

#### Paso 2 — Puntaje de 0 a 100

| Criterio | Peso por defecto | Dónde se calcula |
|---|---:|---|
| Especialidad | 30 | `recomendacion/motor.py:36-41` |
| Distancia | 25 | `recomendacion/motor.py:44-54` |
| Calificación | 20 | `recomendacion/motor.py:57-62` |
| Experiencia | 10 | `recomendacion/motor.py:65-68` |
| Disponibilidad inmediata | 10 | `recomendacion/motor.py:71-79` |
| Suscripción premium | 5 | `recomendacion/motor.py:82-91` |

- Los pesos se leen de `config/settings.py:264-271` y se pueden cambiar por
  `.env` sin tocar el código.
- El puntaje final es la suma de `peso × factor`, donde cada factor va de 0 a 1
  (`recomendacion/motor.py:116-123`).
- Los motivos son frases cortas que explican el puntaje, por ejemplo
  “Misma especialidad” o “A 2,3 km de la zona” (`:118-123`).

#### Paso 3 — Guardar el top 3

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| Ordenar y recortar | `recomendacion/motor.py:155-156` | Ordena de mayor a menor y toma `RECOMENDACION_TOP` (3 por defecto). |
| Reemplazar anteriores | `recomendacion/motor.py:158-159` y `:173` | Borra las recomendaciones previas y guarda las nuevas en una transacción. |
| Modelo del resultado | `recomendacion/models.py:13-50` | Guarda solicitud, trabajador, puntaje, posición, distancia, motivos y fecha. |
| Regla de unicidad | `recomendacion/models.py:36-41` | Un trabajador no se repite para la misma solicitud. |
| Listar | `recomendacion/motor.py:176-181` | Consulta ordenada por posición y puntaje. |
| Analizar y recomendar | `recomendacion/motor.py:184-187` | Clasifica la urgencia y luego recomienda. |
| Permiso de lectura | `recomendacion/motor.py:190-194` | Solo el cliente dueño, el trabajador asignado y el administrador. |

#### Pantalla y acciones

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| Rutas | `recomendacion/urls.py:7-10` | `/recomendaciones/solicitud/<id>` y `/regenerar`. |
| Ver | `recomendacion/views.py:29-47` | Carga la solicitud, verifica permiso y calcula si aún no hay datos. |
| Regenerar | `recomendacion/views.py:50-70` | Solo POST, solo pendientes y con límite de 5 por minuto. |
| Límite | `recomendacion/views.py:18-26` | Evita que un clic repetido recalcule sin parar. |
| Plantilla | `templates/recomendacion/recomendaciones.html:19-28` y `:31-57` | Muestra urgencia, confianza, resumen, puntaje y motivos. |
| Botón de acceso | `templates/solicitudes/mis_solicitudes.html:72-73` | “Ver trabajadores recomendados”. |
| Actualizar | `templates/recomendacion/recomendaciones.html:65-70` | Formulario POST con `{% csrf_token %}`. |

### b) Explicación de 30-60 segundos

> “El motor es un embudo. Primero descarta a quien no puede atender: no está
> aprobado, no está disponible, no cubre el horario o la zona. A los que quedan
> los puntúa con seis criterios: especialidad, cercanía, calificación,
> experiencia, disponibilidad y premium. Cada criterio vale entre 0 y 1 y se
> multiplica por su peso; la suma da un puntaje de 0 a 100. Se ordenan, se toma
> el top 3 y se guarda en `RecomendacionIA` con los motivos, para que el cliente
> vea por qué se eligió a cada trabajador y para poder auditar el resultado.”

### c) Conceptos que debes saber explicar

- **Embudo:** filtrar primero lo imposible y puntuar después lo posible. Evita
  calcular distancias para quien ni siquiera está aprobado.
- **Restricción dura vs. puntaje:** estar aprobado es obligatorio (si no, se
  descarta); la calificación solo suma puntos.
- **Haversine:** fórmula que calcula la distancia entre dos puntos de la Tierra
  usando su latitud y longitud (`cobertura.py:24-34`). Analogía: medir en línea
  recta sobre un mapa, no la ruta por calles.
- **Normalizar:** llevar cada criterio a una escala de 0 a 1 para poder sumarlos.
  Ejemplo: 10 años de experiencia → 1,0; 5 años → 0,5 (`motor.py:65-68`).
- **Peso:** importancia de cada criterio. La suma debe dar 100 para que el
  puntaje quede en escala de 100 (`settings.py:262-271`).
- **Suma ponderada:** `30×1 + 25×0,8 + 20×0,9 + ...` (`motor.py:116-123`).
- **Top N:** los N mejores. Aquí 3 por defecto (`settings.py:272`).
- **`transaction.atomic`:** todo o nada. Si falla una escritura, no quedan
  recomendaciones a medias (`motor.py:132`).
- **Reemplazar vs. duplicar:** antes de guardar se borran las anteriores, así
  regenerar no acumula filas (`motor.py:158-159`).
- **`select_related` / `prefetch_related`:** traen relaciones en menos consultas
  (`cobertura.py:115-116`; `motor.py:179`).
- **Rate limit:** máximo de acciones por minuto; aquí 5 regeneraciones
  (`views.py:18-26`).
- **403 vs. 404:** si el usuario no tiene permiso, `PermissionDenied` (403); si
  la solicitud no existe, `get_object_or_404` (404).

### d) Preguntas probables del instructor

1. **¿Cómo se elige a los trabajadores?**
   Primero se filtran por cobertura y aprobación; luego se puntúan y se ordenan
   (`cobertura.py:85-118`; `motor.py:143-156`).
2. **¿Qué pasa si un trabajador no tiene cobertura?**
   No es candidato. Si se llama al puntaje sin cobertura, devuelve 0 y el
   motivo “No tiene cobertura registrada” (`motor.py:97-99`).
3. **¿Cómo se calcula la distancia?**
   Con Haversine entre las coordenadas de la solicitud y el centro de la
   localidad cubierta (`cobertura.py:24-34` y `:126-145`).
4. **¿Qué pasa si no hay coordenadas?**
   La distancia es 0 y el motivo lo indica; el sistema no se rompe
   (`motor.py:52-53`).
5. **¿Los pesos son fijos?**
   No. Se leen de `settings.RECOMENDACION_PESOS` y se pueden cambiar por `.env`
   (`settings.py:264-271`).
6. **¿Por qué la especialidad vale 30?**
   Porque es el criterio que más influye en que el trabajador pueda hacer el
   trabajo; es una decisión de negocio configurable, no una verdad absoluta.
7. **¿Cómo se guarda el resultado?**
   En `RecomendacionIA`, con posición, puntaje, distancia y motivos
   (`models.py:13-50`).
8. **¿Qué pasa si dos personas regeneran al mismo tiempo?**
   La escritura está en `transaction.atomic` y cada ejecución reemplaza el top
   (`motor.py:132` y `:158-159`). La restricción única evita duplicar el mismo
   trabajador para la misma solicitud (`models.py:36-41`).
9. **¿Quién puede ver las recomendaciones?**
   El cliente dueño, el trabajador asignado y el administrador
   (`motor.py:190-194`).
10. **¿Por qué regenerar es solo POST?**
    Porque cambia datos. Además exige CSRF y tiene límite por usuario
    (`views.py:50-70`).
11. **¿Qué pasa si la solicitud ya no está pendiente?**
    No se puede regenerar; se avisa y se redirige (`views.py:56-58`).
12. **¿Esto es un modelo de lenguaje?**
    No. Es un ranking con reglas y una regresión logística para la urgencia; no
    genera texto ni conversa.

---

## 3. Cómo demostrarlo en la sustentación

### Preparación

```bash
python manage.py migrate
python manage.py seed
python manage.py entrenar_clasificador --probar
python manage.py seed_recomendaciones
python manage.py runserver
```

- `seed` crea los usuarios y datos base (incluido el cliente demo).
- `entrenar_clasificador --probar` entrena y muestra tres clasificaciones de
  ejemplo (`entrenar_clasificador.py:42-54`).
- `seed_recomendaciones` crea dos solicitudes demo si el cliente demo no tiene
  ninguna y calcula el top 3 (`seed_recomendaciones.py:59-69`).

### Recorrido en pantalla

1. Entra como cliente (`cliente@cambell.com`).
2. Abre “Mis solicitudes” y pulsa **“Ver trabajadores recomendados”**
   (`templates/solicitudes/mis_solicitudes.html:72-73`).
3. Muestra la urgencia detectada, la confianza y el resumen
   (`templates/recomendacion/recomendaciones.html:19-28`).
4. Muestra el top 3 con puntaje, estrellas, distancia y motivos
   (`:31-57`).
5. Pulsa **“Actualizar recomendaciones”** (`:65-70`) y explica el límite de 5
   por minuto.
6. Crea una solicitud nueva y muestra que la urgencia se calcula al crearla
   (`solicitudes/servicios.py:59-66`).

### Pruebas

```bash
python manage.py test recomendacion
```

**Verificado en esta revisión:** `Ran 31 tests in 8.5s` → **OK**.

Las pruebas cubren:

- Clasificador, reglas de respaldo, firma y recorte de texto
  (`recomendacion/tests.py:94-187`).
- Pesos, Haversine, premium y disponibilidad (`:189-281`).
- Top 3, orden, aprobados, regeneración y permisos (`:283-348`).
- Vistas, 403, login y límite de regeneración (`:350-415`).
- Comando `seed_recomendaciones` e idempotencia (`:417-429`).

### Explicación global de 60 segundos

> “Cuando el cliente publica una solicitud, el sistema clasifica la urgencia con
> un modelo local de TF-IDF y regresión logística, y genera un resumen corto.
> Luego el motor descarta a los trabajadores que no están aprobados, disponibles
> o no cubren la zona, y puntúa a los demás con seis criterios ponderados.
> Guarda el top 3 en `RecomendacionIA` con los motivos. El cliente puede ver y
> actualizar el ranking. Todo funciona sin servicios de IA de pago y, si el
> modelo no está o falla, usa reglas por palabras clave.”

---

## 4. Límites y honestidad

- **No es IA generativa:** no escribe respuestas ni conversa. El “resumen” es un
  recorte del texto (`clasificador.py:217-226`).
- **El corpus es pequeño:** 30 ejemplos iniciales más las solicitudes reales
  etiquetadas. Con pocos datos, las reglas por palabras clave siguen siendo un
  respaldo importante.
- **No se reentrena automáticamente:** hay que ejecutar
  `entrenar_clasificador`; no ocurre en cada solicitud.
- **Estado actual del modelo:** en el repositorio existe
  `recomendacion/modelos/clasificador.joblib`, pero **no vi su archivo
  `.sha256`**. Por seguridad, `_cargar_modelo` no carga un modelo sin firma
  (`clasificador.py:89-105`), así que hasta ejecutar el comando de entrenamiento
  se usan las reglas por palabras clave. No ejecuté el entrenamiento en esta
  revisión para no modificar archivos del proyecto; solo ejecuté las pruebas.
- **No se probó con volumen real** de solicitudes ni con trabajadores reales; las
  pruebas usan una base temporal.
- **El puntaje no garantiza calidad:** es un ordenamiento según los criterios
  configurados, no una predicción de satisfacción.
- **No se hicieron llamadas a servicios externos de IA** en esta parte.

---

## 5. Resumen para la sustentación

| Pregunta | Respuesta corta |
|---|---|
| ¿Dónde está la IA? | `recomendacion/clasificador.py` y `recomendacion/motor.py`. |
| ¿Qué algoritmo usa? | TF-IDF + regresión logística para urgencia; suma ponderada para el ranking. |
| ¿De dónde aprende? | Corpus inicial + solicitudes reales etiquetadas. |
| ¿Qué pasa si no hay modelo? | Reglas por palabras clave; el sistema sigue funcionando. |
| ¿Cómo evita ejecutar código malicioso? | Firma HMAC del archivo `.joblib` antes de cargarlo. |
| ¿Cómo elige al trabajador? | Descarta incompatibles y puntúa seis criterios de 0 a 100. |
| ¿Dónde guarda el resultado? | En `RecomendacionIA` (top 3 con motivos). |
| ¿Cómo lo demuestro? | `seed`, `entrenar_clasificador --probar`, `seed_recomendaciones` y la pantalla de recomendaciones. |
| ¿Cómo lo pruebo? | `python manage.py test recomendacion` → 31 tests OK. |

---

# PARTE 5 — PRUEBAS, CALIDAD, SEGURIDAD Y DESPLIEGUE

> Esta parte responde a la pregunta que suele venir después de la demo:
> **“¿y cómo sabemos que esto funciona y que se puede poner en producción?”**
>
> La respuesta tiene cuatro piezas: pruebas automáticas, controles de calidad,
> configuración segura y pasos de despliegue. Al final se indican los límites
> reales para no prometer más de lo que el repositorio hace hoy.

---

## 1. Pruebas automáticas

### a) Dónde están y cómo se ejecutan

| Pieza | Archivo o comando | Qué demuestra |
|---|---|---|
| Suite completa | `python manage.py test` (`README.md:217`) | Ejecuta todas las pruebas de todas las apps. |
| Pruebas por app | `usuarios/test_*.py`, `solicitudes/test_*.py`, `pagos/test_*.py`, `panel_admin/test_*.py`, `mensajeria/test_*.py`, `recomendacion/tests.py`, `config/tests.py` | Cada función importante tiene su prueba al lado del código. |
| Configuración y seguridad | `config/tests.py:38-80` | `STATIC_ROOT`, `DEBUG` apagado por defecto, HTTPS y cookies seguras en producción. |
| Validadores | `config/test_validadores.py:15-162` | Nombres, correos, documentos, NIT, teléfonos, direcciones y textos. |
| Motor de IA | `recomendacion/tests.py:94-429` | Clasificador, pesos, Haversine, top 3, permisos, vistas y seed. |
| Seguridad de reportes | `pagos/test_reportes_seguridad.py`, `panel_admin/test_exportacion_seguridad.py`, `solicitudes/test_historial_pdf.py` | Fórmulas, permisos, límites y descargas. |

**Resultado verificado en esta revisión:**

```text
Ran 725 tests in 208.787s
OK
```

Es decir: **725 pruebas pasaron** y ninguna falló.

### b) Qué tipos de prueba hay

- **Unitarias:** prueban una función o un cálculo aislado. Ejemplo: Haversine o
  un validador de cédula (`config/test_validadores.py`).
- **De integración:** prueban vista + formulario + base de datos. Ejemplo: crear
  una solicitud y comprobar que se guardaron urgencia y recomendaciones
  (`recomendacion/tests.py:284-291`).
- **De permisos:** comprueban que un rol recibe `403` o que un visitante va al
  login (`recomendacion/tests.py:350-380`).
- **De regresión:** cada error corregido deja una prueba para que no vuelva a
  aparecer.
- **Con dobles (*mocks*):** las integraciones externas (Face++, Google, Firebase)
  se simulan; no se llaman servicios reales en la suite.

### c) Explicación de 30-60 segundos

> “Las pruebas automáticas son un botón que repite cientos de revisiones en
> minutos. Django crea una base de datos temporal, ejecuta cada prueba y la
> borra al final. Hay pruebas unitarias de cálculos y validadores, pruebas de
> integración de vistas y formularios, y pruebas de permisos. Hoy la suite
> completa tiene 725 pruebas y pasa entera. Eso permite cambiar código con más
> confianza: si algo se rompe, la prueba lo avisa antes de la sustentación.”

### d) Conceptos que debes saber explicar

- **Prueba automática:** código que ejecuta otro código y compara el resultado
  con lo esperado.
- **`assert`:** afirmación. Si es falsa, la prueba falla.
- **Base de datos de prueba:** Django crea una base temporal; no toca
  `db.sqlite3`.
- **Prueba unitaria vs. de integración:** la unitaria aísla una pieza; la de
  integración conecta varias.
- **Mock:** objeto falso que simula un servicio externo para no depender de
  internet ni gastar llamadas.
- **Regresión:** volver a fallar por un cambio nuevo. La prueba de regresión
  protege ese caso.
- **Cobertura:** porcentaje del código ejecutado por las pruebas. **No** se midió
  aquí; no se debe afirmar un porcentaje sin ejecutarla.

---

## 2. Controles de calidad

| Control | Comando | Resultado en esta revisión |
|---|---|---|
| Configuración general | `python manage.py check` | `System check identified no issues (0 silenced).` |
| Configuración de despliegue | `DEBUG=False SECRET_KEY='...' python manage.py check --deploy` | `System check identified no issues (0 silenced).` |
| Migraciones pendientes | `python manage.py makemigrations --check --dry-run` | `No changes detected`. |
| Pruebas | `python manage.py test` | `725 tests OK`. |
| Análisis estático | `bandit -q -r ...` (`README.md:336`) | Documentado en `SEGURIDAD.md:14-24`: 0 hallazgos MEDIUM/HIGH. |
| Dependencias | `pip-audit --local` y `pip-audit -r requirements.txt` (`README.md:337`) | Documentado en `SEGURIDAD.md:14-24`: sin vulnerabilidades conocidas. |
| Versiones fijas | `requirements.txt:1-21` | Todas las dependencias tienen versión exacta. |

**Honestidad:** `bandit` y `pip-audit` **no se volvieron a ejecutar** en esta
revisión; el resultado que se cita es el registrado en `SEGURIDAD.md` con fecha
18/11/2026. Las 725 pruebas y los dos `check` sí se ejecutaron ahora.

### Explicación de 30-60 segundos

> “Antes de desplegar corren cuatro controles: `check` revisa la configuración;
> `check --deploy` revisa que producción tenga HTTPS, cookies seguras y una clave
> válida; `makemigrations --check` confirma que no falta ninguna migración; y
> `bandit` con `pip-audit` buscan fallos de seguridad y dependencias vulnerables.
> Las versiones están fijas en `requirements.txt` para que el servidor instale
> exactamente lo que se probó.”

---

## 3. Seguridad de la configuración

### a) Dónde está

| Control | Archivo y líneas | Qué hace |
|---|---|---|
| `DEBUG` apagado por defecto | `config/settings.py:27` | Sin variable, producción es el modo seguro. |
| `SECRET_KEY` obligatoria | `config/settings.py:28-34` | Con `DEBUG=False` no arranca sin clave. |
| Hosts permitidos | `config/settings.py:36` | Solo acepta los dominios declarados en `ALLOWED_HOSTS`. |
| Middleware de sesión, CSRF y auth | `config/settings.py:63-75` | Activa sesiones, token CSRF, autenticación y `X-Frame-Options`. |
| HTTPS y cookies seguras | `config/settings.py:122-138` | Redirección a HTTPS, cookies `Secure`, HSTS, `nosniff`, `Referrer-Policy` y `DENY`. |
| Proxy inverso | `config/settings.py:142-143` | Solo confía en `X-Forwarded-Proto` si se activa explícitamente. |
| Validadores de contraseña | `config/settings.py:196-210` | Longitud mínima, contraseñas comunes y solo numéricas. |
| Bloqueos y límites | `config/settings.py:325-342` | Intentos por cuenta e IP, recuperación y exportaciones. |
| Estáticos y subidos | `config/settings.py:219-229` | `STATIC_ROOT`, `uploads/` privado y límites de subida. |
| Correo | `config/settings.py:230-242` | SMTP si hay credenciales; si no, consola. |
| Archivos públicos | `config/urls.py:28-37` | En desarrollo solo se sirven imágenes de anuncios. |
| Secretos fuera del repositorio | `.gitignore:1-14` | Ignora `.env`, base SQLite, `uploads/`, credenciales Firebase y modelos `.joblib`. |
| `seed` no corre en producción | `usuarios/management/commands/seed.py:128-132` | Aborta con `CommandError` si `DEBUG=False`. |
| Páginas de error | `templates/403.html`, `404.html`, `500.html` | Errores con la apariencia del sitio, sin trazas internas. |
| Cifrado de archivos | `usuarios/cifrado.py:28-42` | Documentos y selfies con AES-GCM. |

### b) Explicación de 30-60 segundos

> “La configuración segura no depende de que alguien se acuerde: está en
> `settings.py`. Sin `DEBUG`, Django exige `SECRET_KEY`, obliga HTTPS, marca las
> cookies como `Secure`, activa HSTS y bloquea el sitio dentro de un marco.
> `.gitignore` impide subir `.env`, la base, los archivos subidos y las
> credenciales de Firebase. El comando `seed`, que crea cuentas demo, se niega a
> correr en producción. Y los documentos sensibles no se sirven por URL pública:
> se descargan por una vista que valida permisos.”

### c) Conceptos que debes saber explicar

- **`DEBUG=False`:** no muestra trazas ni sirve archivos de desarrollo. Es el
  modo de producción.
- **`SECRET_KEY`:** clave con la que Django firma sesiones y tokens. Si se filtra,
  hay que rotarla.
- **`ALLOWED_HOSTS`:** lista de dominios aceptados; evita ataques de *Host header*.
- **HTTPS:** tráfico cifrado. HSTS le dice al navegador que siempre use HTTPS.
- **Cookie `Secure`:** solo viaja por HTTPS.
- **`nosniff`:** impide que el navegador “adivine” el tipo de archivo.
- **`X-Frame-Options: DENY`:** impide meter el sitio en un iframe ajeno
  (*clickjacking*).
- **Proxy inverso:** servidor (Nginx, Caddy) que recibe HTTPS y pasa la petición a
  Django. `TRUST_PROXY_SSL_HEADER` solo se activa si ese proxy es de confianza.
- **`collectstatic`:** copia CSS, JS e imágenes a `staticfiles/` para que el
  servidor web los sirva.
- **`STATIC_ROOT`:** carpeta destino de `collectstatic` (`settings.py:222`).
- **Media privada:** `uploads/` no debe exponerse como carpeta pública; las
  descargas pasan por vistas con permisos.

---

## 4. Despliegue paso a paso

### a) Punto de entrada del servidor

| Pieza | Archivo y líneas | Qué hace |
|---|---|---|
| WSGI | `config/wsgi.py:1-6` | Interfaz para servidores WSGI (por ejemplo Gunicorn o uWSGI). |
| ASGI | `config/asgi.py:1-6` | Interfaz para servidores asíncronos. |
| Tareas programadas | `tareas/management/commands/tareas_programadas.py:15-30` | Ejecuta las tareas que en Java corrían con `@Scheduled`. |
| Programación con cron | `README.md:223-235` | Ejemplo de reasignación cada hora y limpieza diaria. |

### b) Lista de verificación para producción

| Paso | Qué hacer | Dónde se configura |
|---|---|---|
| 1 | `DEBUG=False` | `.env` / entorno |
| 2 | `SECRET_KEY` larga y aleatoria, desde un gestor de secretos | `.env` / entorno |
| 3 | `ALLOWED_HOSTS` con el dominio real | `.env` / entorno |
| 4 | Base de datos: MySQL/MariaDB si hay usuarios reales | `DB_ENGINE=mysql` (`settings.py:97-116`) |
| 5 | `pip install -r requirements.txt` con versiones fijas | `requirements.txt:1-21` |
| 6 | `python manage.py migrate` | base de datos |
| 7 | `python manage.py collectstatic` | `STATIC_ROOT` (`settings.py:222`) |
| 8 | Servir con un servidor WSGI (Gunicorn/uWSGI), no con `runserver` | `config/wsgi.py` |
| 9 | HTTPS en el proxy y, si aplica, `TRUST_PROXY_SSL_HEADER=True` | `settings.py:122-143` |
| 10 | Programar `python manage.py tareas_programadas` en cron | `README.md:223-235` |
| 11 | No exponer `uploads/`; servir archivos por las vistas protegidas | `config/urls.py:28-37` |
| 12 | Configurar correo SMTP real si se usan recuperaciones | `settings.py:230-242` |
| 13 | Ejecutar `check --deploy`, `test`, `bandit` y `pip-audit` | `README.md:319-337` |

### c) Explicación de 30-60 segundos

> “Para desplegar no se usa `runserver`: se usa un servidor WSGI como Gunicorn,
> con `DEBUG=False`, una `SECRET_KEY` real, `ALLOWED_HOSTS` con el dominio y una
> base de datos de producción. Se instalan las versiones fijas, se aplican las
> migraciones, se ejecuta `collectstatic` y se configura HTTPS en el proxy. Las
> tareas que en Java eran `@Scheduled` se programan con cron. Los archivos
> subidos no se exponen como carpeta pública: se descargan por vistas que validan
> permisos.”

---

## 5. Límites reales (para no prometer de más)

- **No hay despliegue hecho en este repositorio.** No encontré `Dockerfile`,
  `Procfile`, `docker-compose`, configuración de Gunicorn ni carpeta `.github`
  con integración continua.
- **No hay CI automatizado.** Las verificaciones se ejecutan a mano; la
  recomendación está en `SEGURIDAD.md:181-227`.
- **`bandit` y `pip-audit` no se reejecutaron ahora.** El resultado citado es el
  de `SEGURIDAD.md` (18/11/2026).
- **La suite creció:** `SEGURIDAD.md` registra 673 pruebas; hoy la suite tiene
  **725** y pasa completa.
- **No se midió cobertura** de código; no conviene afirmar un porcentaje.
- **MySQL no se probó** en esta revisión; solo se leyó la configuración
  (`settings.py:97-116`).
- **La caché es local.** Los límites por minuto funcionan con un proceso; con
  varios procesos o servidores hace falta Redis/Memcached (`SEGURIDAD.md:186-189`).
- **El correo sale por consola** si no hay `EMAIL_HOST_USER` y
  `EMAIL_HOST_PASSWORD` (`settings.py:230-242`).
- **El pago es simulado.** No hay pasarela real; al integrarla hay que validar
  webhooks y no confiar en el monto del cliente (`SEGURIDAD.md:203-205`).
- **No hay segundo factor (2FA)** para administradores; está recomendado en
  `SEGURIDAD.md:194-195`.
- **No hay monitoreo ni alertas** configuradas; está recomendado en
  `SEGURIDAD.md:213-214`.

---

## 6. Preguntas probables del instructor

1. **¿Cuántas pruebas tiene el proyecto?**
   725, y pasan completas (`Ran 725 tests ... OK`).
2. **¿Qué comando las ejecuta?**
   `python manage.py test` (`README.md:217`).
3. **¿Qué diferencia hay entre `check` y `test`?**
   `check` valida configuración, rutas y modelos; `test` ejecuta la suite en una
   base temporal.
4. **¿Qué revisa `check --deploy`?**
   Configuración insegura de producción: `DEBUG`, `SECRET_KEY`, HTTPS, cookies,
   HSTS y hosts (`README.md:334`).
5. **¿Cómo sabes que no faltan migraciones?**
   Con `python manage.py makemigrations --check --dry-run`; respondió
   `No changes detected`.
6. **¿Qué hace `collectstatic`?**
   Copia los estáticos a `STATIC_ROOT` (`settings.py:222`) para que el servidor
   web los sirva.
7. **¿Por qué no se usa `runserver` en producción?**
   Porque es un servidor de desarrollo: no está pensado para carga real ni para
   seguridad. Se usa un servidor WSGI (`config/wsgi.py`).
8. **¿Cómo se protegen los archivos subidos?**
   `uploads/` no se sirve como carpeta pública; las descargas pasan por vistas
   con permisos y los documentos se cifran con AES-GCM
   (`usuarios/cifrado.py:28-42`).
9. **¿Qué pasa si alguien ejecuta `seed` en producción?**
   Aborta: solo funciona con `DEBUG=True` (`seed.py:128-132`).
10. **¿Qué falta antes de un despliegue real?**
    CI, caché compartida, 2FA para administradores, pasarela de pago real,
    monitoreo, backups y revisión de retención de datos
    (`SEGURIDAD.md:181-227`).

---

## 7. Resumen para la sustentación

| Pregunta | Respuesta corta |
|---|---|
| ¿Cómo se prueba? | `python manage.py test` → 725 pruebas OK. |
| ¿Cómo se valida la configuración? | `manage.py check` y `check --deploy` sin advertencias. |
| ¿Cómo se revisan dependencias? | Versiones fijas + `bandit` y `pip-audit` (documentado). |
| ¿Cómo se protege producción? | `DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS`, HTTPS, cookies seguras y HSTS. |
| ¿Cómo se despliega? | Servidor WSGI, migraciones, `collectstatic`, HTTPS y cron para tareas. |
| ¿Qué falta? | CI, caché compartida, 2FA, pasarela real, monitoreo y backups. |

---

# PARTE 6 — GLOSARIO Y REPASO

> **Cómo usar esta parte.** Primero lee el glosario por encima, sin memorizar.
> Después practica las 15 preguntas en voz alta. Al final están los 5 archivos
> que conviene abrir si solo queda una hora antes de la sustentación.
>
> **Nota de honestidad.** Los números de línea se verificaron el 3/12/2026,
> después de las correcciones de seguridad. Si alguien mueve el código, la cita
> puede correrse: busca el nombre de la función con `grep -n "nombre" archivo.py`.
> Al cerrar esta guía, la suite completa reportó **725 pruebas OK**.

---

## 1. Glosario

### 1.1 Django, web y arquitectura

| Término | Definición de una línea | Dónde verlo |
|---|---|---|
| **Framework** | Herramienta que ya trae piezas hechas para no empezar de cero; Django es el framework web de este proyecto. | `config/settings.py:39-61` |
| **Proyecto** | La configuración global: ajustes, rutas principales y apps conectadas. Aquí se llama `config`. | `config/settings.py:1-10`, `config/urls.py:12-50` |
| **App** | Paquete con una responsabilidad concreta dentro del proyecto (usuarios, pagos, solicitudes…). | `config/settings.py:39-61` |
| **URLconf** | El “directorio” que decide qué vista atiende cada URL. | `config/urls.py:12-50`, `usuarios/urls.py:9-25` |
| **Ruta / endpoint** | Una URL concreta que ejecuta una acción, por ejemplo `/login` o `/solicitudes/nueva`. | `usuarios/urls.py:9-25`, `solicitudes/urls.py:7-26` |
| **Vista** | Función o clase que recibe la petición, decide qué hacer y devuelve una respuesta. | `usuarios/views.py:48`, `solicitudes/views.py:18` |
| **Plantilla** | Archivo HTML con marcas de Django (`{{ variable }}`, `{% if %}`) que arma la página final. | `usuarios/views.py:259`, `templates/usuarios/login.html:1` |
| **Context processor** | Función que agrega datos a todas las plantillas sin que cada vista los pase. | `config/settings.py:86-91`, `usuarios/contexto.py:1` |
| **Modelo** | Clase de Python que representa una tabla de la base de datos. | `usuarios/models.py:77`, `solicitudes/models.py:117` |
| **ORM** | Traductor entre objetos Python y tablas SQL; evita escribir SQL a mano. | `usuarios/models.py:54-74` |
| **QuerySet** | Consulta perezosa a la base: se arma con `.filter()` y se ejecuta cuando se recorre o se convierte en lista. | `solicitudes/servicios.py:211-213` |
| **Migración** | Archivo versionado que describe un cambio en las tablas. | `usuarios/migrations/0001_initial.py`, `solicitudes/migrations/0001_initial.py` |
| **`makemigrations` / `migrate`** | El primero crea el archivo de migración; el segundo lo aplica a la base. | `README.md:210-211` |
| **Formulario / `ModelForm`** | Clase que valida los datos que llegan del navegador y, si todo está bien, los guarda. | `usuarios/forms.py:69`, `usuarios/forms.py:39` |
| **`is_valid()` / `cleaned_data`** | `is_valid()` dispara las validaciones; `cleaned_data` son los datos ya limpios y convertidos. | `usuarios/forms.py:288-290` |
| **`ValidationError`** | Error controlado de validación; Django lo muestra en el formulario en vez de romper la página. | `solicitudes/models.py:192-193` |
| **CRUD** | Crear, leer, actualizar y eliminar. Es el ciclo básico de casi todo sistema. | `anuncios/urls.py:9-12`, `anuncios/views.py:24-77` |
| **MTV / MVC** | Dos nombres para la misma idea: Modelo (datos), Plantilla (lo que se ve) y Vista (quien coordina); en MVC clásico se llaman Modelo, Vista y Controlador. | `config/settings.py:80-94` |
| **Capa de servicios** | Archivo donde viven las reglas de negocio, separadas de la vista y del formulario. | `solicitudes/servicios.py:19-68` |
| **Decorador** | Función que envuelve a otra para agregar una comprobación, por ejemplo “solo administradores”. | `usuarios/permisos.py:37-67` |
| **Middleware** | Capa que procesa todas las peticiones o respuestas antes o después de la vista. | `usuarios/middleware.py:20-61` |
| **Petición / respuesta** | La petición es lo que envía el navegador; la respuesta es el HTML, archivo o redirección que devuelve Django. | `usuarios/views.py:48-88` |
| **GET / POST** | GET pide una página; POST envía datos o ejecuta una acción que cambia algo. | `anuncios/urls.py:10-12` |
| **Redirección** | Respuesta 302 que manda al navegador a otra URL. | `usuarios/views.py:64` |
| **Multipart** | Formato de formulario que permite enviar archivos además de texto. | `usuarios/views.py:114-115` |
| **Tipo MIME** | Etiqueta que dice qué tipo de archivo es: `image/png`, `application/pdf`, etc. | `usuarios/views.py:354` |
| **Sesión** | Memoria del servidor asociada a una cookie; allí se guarda quién inició sesión. | `config/settings.py:64-68` |
| **Cookie** | Dato pequeño que el navegador guarda y reenvía en cada petición. | `config/settings.py:126-127` |
| **JSON** | Formato de texto con llaves y valores que usan las APIs para intercambiar datos. | `templates/mensajeria/firebase-messaging-sw.js:9` |
| **API** | Interfaz para que dos sistemas hablen entre sí; por ejemplo, Cambell con Face++ o con Google. | `usuarios/estrategias_verificacion.py:47-104` |
| **OAuth 2.0** | Estándar para iniciar sesión con otro servicio sin compartir la contraseña. | `config/settings.py:152-191` |
| **Callback** | URL a la que el proveedor externo devuelve al usuario después de autorizar. | `config/urls.py:44` |
| **Token** | Credencial temporal que prueba un permiso o una identidad. | `usuarios/servicios.py:117-147` |
| **Timeout** | Tiempo máximo de espera antes de dar una llamada por fallida. | `usuarios/estrategias_verificacion.py:102` |
| **Fallback** | Plan B cuando la vía principal no funciona. | `usuarios/estrategias_verificacion.py:139`, `recomendacion/clasificador.py:190-210` |
| **Fail-safe** | Ante la duda, elegir la opción segura: dejar pendiente, no aprobar ni borrar. | `usuarios/verificacion_facial.py:67-113` |
| **Rate limit** | Límite de intentos o acciones por minuto para evitar abuso. | `config/limites.py:9-18` |

### 1.2 Datos, modelos y negocio

| Término | Definición de una línea | Dónde verlo |
|---|---|---|
| **Rol** | Perfil de permisos: cliente, trabajador, administrador o aliado comercial. | `usuarios/models.py:41-45` |
| **Estado de verificación** | Situación de la identidad de un trabajador: pendiente, aprobado o rechazado. | `usuarios/models.py:48-51` |
| **Usuario** | Modelo de persona; usa el correo como identificador, no un `username`. | `usuarios/models.py:77`, `:188-189` |
| **Correo único** | La base impide que dos cuentas tengan el mismo correo. | `usuarios/models.py:79` |
| **Bloqueo manual** | El administrador marca `bloqueado=True`; Django lo trata como inactivo y no lo deja entrar. | `usuarios/models.py:175`, `:199-201` |
| **Bloqueo temporal** | Castigo automático tras varios intentos fallidos; dura los minutos configurados. | `usuarios/models.py:181-182`, `:216-219` |
| **`is_active`** | Propiedad que Django consulta para permitir o negar el inicio de sesión. | `usuarios/models.py:199-201` |
| **Permiso / 403** | `PermissionDenied` corta la acción y devuelve “prohibido” cuando el usuario no tiene derecho. | `usuarios/permisos.py:48-49`, `usuarios/views.py:291-292` |
| **Solicitud** | El servicio que pide un cliente: descripción, categoría, zona, precio y estado. | `solicitudes/models.py:117-173` |
| **Estado de solicitud** | Ciclo de vida: pendiente, aceptada, rechazada, completada, cancelada o no atendida. | `solicitudes/models.py:97-103` |
| **Urgencia** | Clasificación baja, media o alta que calcula el sistema. | `solicitudes/models.py:106-109` |
| **Categoría** | Oficio del servicio: plomería, electricidad, cerrajería, etc. | `solicitudes/models.py:29-35` |
| **Código de finalización** | Código corto que el cliente dicta al trabajador para cerrar el servicio. | `solicitudes/servicios.py:23-25` |
| **Transacción atómica** | Bloque de operaciones que se guardan todas o no se guarda ninguna. | `solicitudes/servicios.py:71` |
| **`select_for_update`** | Bloquea una fila mientras se actualiza para que dos procesos no la pisen. | `solicitudes/servicios.py:161` |
| **Condición de carrera** | Dos personas intentan aceptar la misma solicitud al mismo tiempo; gana una sola. | `solicitudes/servicios.py:73-80` |
| **Error de negocio** | Excepción propia (`ErrorSolicitud`, `ErrorPago`, `ErrorAnuncio`) con un mensaje para la persona. | `solicitudes/servicios.py:19`, `pagos/servicios.py:25` |
| **`DoesNotExist`** | Error del ORM cuando se busca un registro que no existe. | `solicitudes/servicios.py:34-38` |
| **404 vs. 403** | 404 significa “no existe”; 403 significa “existe, pero no tienes permiso”. | `usuarios/views.py:291-297` |
| **ForeignKey** | Relación de una fila con otra tabla; por ejemplo, una solicitud pertenece a un cliente. | `solicitudes/models.py:139-145` |
| **Decimal** | Tipo numérico exacto para dinero; evita errores de redondeo de los `float`. | `solicitudes/models.py:126-132` |
| **Haversine** | Fórmula que calcula la distancia entre dos coordenadas de la Tierra. | `recomendacion/motor.py:44-56` |
| **Calificación** | Puntuación de 1 a 5 que el cliente deja al terminar el servicio. | `solicitudes/models.py:230-239`, `solicitudes/servicios.py:175-208` |
| **Cobertura** | Zona, oficios y horario en los que un trabajador acepta servicios. | `usuarios/models.py:345`, `usuarios/models.py:362` |
| **Horario** | Días y horas en que un trabajador está disponible. | `usuarios/models.py:362-422` |

### 1.3 Seguridad y cuentas

| Término | Definición de una línea | Dónde verlo |
|---|---|---|
| **Hash** | Huella irreversible de una contraseña; no se puede “desencriptar” para volver al texto original. | `usuarios/forms.py:290`, `usuarios/models.py:62` |
| **Sal (salt)** | Valor aleatorio que se agrega a cada contraseña antes del hash para que dos iguales no produzcan el mismo resultado. | `usuarios/forms.py:290` |
| **PBKDF2** | Algoritmo lento y con muchas repeticiones que Django usa por defecto para guardar contraseñas. | `usuarios/forms.py:290`, `config/settings.py:198-212` |
| **CSRF** | Ataque que hace que el navegador de una víctima envíe una petición falsa; se frena con un token secreto en cada formulario. | `config/settings.py:67`, `templates/usuarios/login.html:53` |
| **XSS** | Inyectar JavaScript malicioso en una página; Django escapa las variables por defecto. | `templates/mensajeria/notificaciones.html:142-144` |
| **Inyección SQL** | Meter SQL malicioso en un campo; el ORM parametriza las consultas y lo evita. | `solicitudes/servicios.py:78-80` |
| **Clickjacking** | Engañar al usuario para que haga clic dentro de un iframe ajeno; se corta con `X-Frame-Options: DENY`. | `config/settings.py:139` |
| **HTTPS** | Tráfico cifrado entre navegador y servidor. | `config/settings.py:125` |
| **HSTS** | Cabecera que obliga al navegador a usar HTTPS durante un tiempo. | `config/settings.py:128-132` |
| **Cookie `Secure`** | La cookie solo viaja por HTTPS. | `config/settings.py:126-127` |
| **`HttpOnly` / `SameSite`** | `HttpOnly` impide que JavaScript lea la cookie; `SameSite` limita su envío entre sitios. Django trae valores seguros por defecto para la sesión; aquí se refuerza `Secure`. | `config/settings.py:126-127` |
| **`nosniff`** | Impide que el navegador “adivine” el tipo de archivo y ejecute algo que no corresponde. | `config/settings.py:133` |
| **`Referrer-Policy`** | Controla cuánta información de la URL se envía a otros dominios. | `config/settings.py:134-138` |
| **`SECRET_KEY`** | Clave con la que Django firma sesiones y tokens; si se filtra, hay que rotarla. | `config/settings.py:28-34` |
| **`DEBUG`** | Modo de desarrollo; en producción debe estar apagado para no mostrar trazas ni datos internos. | `config/settings.py:27` |
| **`ALLOWED_HOSTS`** | Lista de dominios que el servidor acepta; evita ataques de *Host header*. | `config/settings.py:36` |
| **`.env`** | Archivo local con variables sensibles; no se sube al repositorio. | `config/settings.py:9`, `.gitignore:1-14` |
| **Proxy inverso** | Servidor (Nginx, Caddy) que recibe HTTPS y pasa la petición a Django. | `config/settings.py:141-144` |
| **AES-GCM** | Cifrado simétrico con autenticación; se usa para documentos y selfies. | `usuarios/cifrado.py:28-42` |
| **IV / nonce** | Valor único que se usa una sola vez en cada cifrado para que dos archivos iguales no se vean igual. | `usuarios/cifrado.py:28-33` |
| **Archivo privado** | Documento o selfie que no se sirve por URL pública; se descarga por una vista con permisos. | `usuarios/views.py:334-361` |
| **`Content-Disposition`** | Cabecera que indica si el archivo se muestra o se descarga, y con qué nombre. | `usuarios/views.py:358` |
| **IDOR** | *Insecure Direct Object Reference*: cambiar un ID en la URL para ver datos de otro. Se evita comprobando el dueño. | `usuarios/views.py:343`, `solicitudes/servicios.py:112` |
| **`Cache-Control: no-store`** | Le dice al navegador que no guarde la página; evita ver datos personales con el botón “atrás”. | `usuarios/middleware.py:37-61` |
| **2FA** | Segundo factor de autenticación (por ejemplo, un código temporal). **No está implementado.** | `SEGURIDAD.md:194-195` |
| **Token de recuperación** | Enlace temporal de un solo uso para restablecer la contraseña. | `usuarios/models.py:585`, `usuarios/servicios.py:117-147` |

### 1.4 APIs, integraciones e IA

| Término | Definición de una línea | Dónde verlo |
|---|---|---|
| **Face++** | Servicio externo que compara la foto del documento con la selfie y devuelve una similitud. | `usuarios/estrategias_verificacion.py:47-104` |
| **Similitud / confianza** | Número de 0 a 100 que indica qué tanto se parecen las dos caras. | `usuarios/verificacion_facial.py:67-113` |
| **Umbral** | Punto de corte: con 75 % o más se aprueba; por debajo queda pendiente. | `config/settings.py:248` |
| **Estrategia manual** | Cuando no hay credenciales de Face++, la verificación queda para revisión humana. | `usuarios/estrategias_verificacion.py:38-45` |
| **Patrón Strategy** | Tener dos formas intercambiables de hacer lo mismo (Face++ o manual) sin llenar la vista de `if`. | `usuarios/estrategias_verificacion.py:28-45` |
| **Google OAuth** | Inicio de sesión con una cuenta de Google sin que Cambell reciba la contraseña. | `config/settings.py:152-191` |
| **Proveedor** | El servicio externo de identidad; aquí, Google. | `config/settings.py:181-191` |
| **Client ID / secret** | Credenciales que identifican a Cambell ante Google; el secret no se muestra ni se registra. | `config/settings.py:155-156` |
| **Scope** | Permisos que se piden a Google; aquí solo perfil y correo. | `config/settings.py:188` |
| **FCM** | Firebase Cloud Messaging: servicio de notificaciones push. | `mensajeria/push.py:37-46` |
| **VAPID** | Clave pública que permite al navegador suscribirse a notificaciones push. | `mensajeria/push.py:42-46` |
| **Service worker** | Script que el navegador ejecuta en segundo plano para recibir push. | `templates/mensajeria/firebase-messaging-sw.js:1-9` |
| **Push** | Notificación que llega al dispositivo aunque la pestaña esté cerrada. | `mensajeria/push.py:97-129` |
| **API de antecedentes** | Consulta externa opcional; si no está configurada, el caso queda para revisión manual. | `usuarios/antecedentes.py:32-80` |
| **TF-IDF** | Técnica que convierte texto en números dando más peso a las palabras distintivas. | `recomendacion/clasificador.py:135-140` |
| **N-grama** | Secuencia de una o dos palabras que el modelo usa como pista. | `recomendacion/clasificador.py:137` |
| **Regresión logística** | Modelo de clasificación que calcula la probabilidad de cada categoría. | `recomendacion/clasificador.py:138` |
| **Aprendizaje supervisado** | Entrenar con ejemplos que ya tienen la respuesta correcta (texto → urgencia). | `recomendacion/clasificador.py:128-140` |
| **Corpus** | Conjunto de ejemplos de entrenamiento. | `recomendacion/clasificador.py:128-133` |
| **Etiqueta** | Respuesta correcta de un ejemplo: `BAJA`, `MEDIA` o `ALTA`. | `recomendacion/clasificador.py:129` |
| **Entrenamiento / inferencia** | Entrenar es aprender de los ejemplos; inferir es usar el modelo ya entrenado para clasificar uno nuevo. | `recomendacion/clasificador.py:119-140`, `:200-214` |
| **Modelo** | Archivo con los números aprendidos; aquí se guarda con `joblib`. | `recomendacion/clasificador.py:135-154` |
| **`joblib` / `pickle`** | Formato para guardar objetos de Python. `pickle` puede ejecutar código si el archivo es malicioso; por eso se firma. | `recomendacion/clasificador.py:89-104`, `:144-154` |
| **Firma HMAC** | Huella con clave secreta que permite detectar si el modelo fue reemplazado. | `recomendacion/clasificador.py:79-104` |
| **SHA-256** | Función hash que produce una huella de 64 caracteres. | `recomendacion/clasificador.py:86` |
| **Confianza** | Porcentaje que el clasificador asigna a su propia respuesta; no es una garantía absoluta. | `recomendacion/clasificador.py:212-214` |
| **Fallback por reglas** | Si el modelo no existe o falla, se usan palabras clave para decidir la urgencia. | `recomendacion/clasificador.py:190-210` |
| **Resumen extractivo** | Resumen que recorta y ordena frases del texto original; no inventa contenido nuevo. | `recomendacion/clasificador.py:217-226` |
| **Suma ponderada** | Puntaje final que suma criterios multiplicados por su peso. | `recomendacion/motor.py:95-124` |
| **Pesos** | Importancia de cada criterio; deben sumar 100. | `config/settings.py:266-273` |
| **Top N** | Los N mejores trabajadores que se muestran; por defecto, 3. | `config/settings.py:274`, `recomendacion/motor.py:133-174` |
| **Premium** | Suscripción de pago que suma un pequeño puntaje al trabajador. | `recomendacion/motor.py:82-94` |
| **Disponibilidad** | Si el trabajador cubre la zona y el horario de la solicitud. | `recomendacion/motor.py:71-81` |

### 1.5 Pruebas, calidad y despliegue

| Término | Definición de una línea | Dónde verlo |
|---|---|---|
| **Prueba automática** | Código que ejecuta otro código y compara el resultado con lo esperado. | `config/tests.py:38-80` |
| **`assert`** | Afirmación que hace fallar la prueba si no se cumple. | `config/tests.py:39-44` |
| **Prueba unitaria / de integración** | La unitaria aísla una pieza; la de integración conecta vista, formulario y base. | `recomendacion/tests.py:94-429` |
| **Mock** | Objeto falso que simula un servicio externo para no depender de internet. | `usuarios/test_verificacion_facial.py:76-79` |
| **Base de datos de prueba** | Base temporal que Django crea y borra al ejecutar la suite; no toca `db.sqlite3`. | `docs/GUIA_SUSTENTACION.md:1963-1964` |
| **Prueba de regresión** | Prueba que se deja para que un error corregido no vuelva a aparecer. | `usuarios/test_seguridad_sesion.py:34-193` |
| **Cobertura** | Porcentaje del código que pasan las pruebas. **No se midió**; no conviene afirmar un número. | `docs/GUIA_SUSTENTACION.md:2109` |
| **CI** | Integración continua: ejecutar pruebas y análisis en cada cambio. **No está configurada.** | `SEGURIDAD.md:215-217` |
| **`bandit`** | Analizador estático de seguridad para Python. | `README.md:334-337` |
| **`pip-audit`** | Revisa si las dependencias tienen vulnerabilidades conocidas. | `README.md:334-337` |
| **`requirements.txt`** | Lista de dependencias con versiones fijas. | `requirements.txt:1-21` |
| **`check` / `check --deploy`** | El primero valida la configuración general; el segundo, la de producción. | `README.md:334-335` |
| **`collectstatic`** | Copia CSS, JS e imágenes a `STATIC_ROOT` para que los sirva el servidor web. | `config/settings.py:224` |
| **`STATIC_ROOT` / `MEDIA_ROOT`** | Carpeta de estáticos publicados y carpeta de archivos subidos, respectivamente. | `config/settings.py:221-229` |
| **WSGI / ASGI** | Interfaces entre Django y el servidor web; WSGI es la clásica y ASGI la asíncrona. | `config/wsgi.py:5-6`, `config/asgi.py:5-6` |
| **`runserver`** | Servidor de desarrollo; no se usa en producción. | `README.md:218` |
| **Cron** | Programador del sistema operativo que ejecuta tareas cada cierto tiempo. | `README.md:229-235` |
| **`seed`** | Comando que crea cuentas demo; se niega a correr con `DEBUG=False`. | `usuarios/management/commands/seed.py:129-133` |
| **Docker** | Empaquetar la app con su entorno. **No se usa en este repositorio.** | `docs/GUIA_SUSTENTACION.md:2100-2102` |

---

## 2. Quince preguntas de práctica

> Respóndelas en voz alta, sin leer. Si te trabas, mira la evidencia y vuelve a
> intentarlo. La idea no es memorizar líneas, sino saber dónde mirar.

### Pregunta 1 — ¿Qué es Cambell y cómo está organizado?

**Respuesta corta:** Es una plataforma web en Django que conecta clientes con
trabajadores informales. El proyecto se llama `config` y se divide en apps:
`usuarios`, `solicitudes`, `pagos`, `anuncios`, `mensajeria`, `panel_admin`,
`recomendacion`, `seguridad` y `tareas`. Cada app tiene modelos, vistas, rutas y
pruebas de su responsabilidad.

**Evidencia:** `config/settings.py:39-61`, `config/urls.py:12-50`.

### Pregunta 2 — ¿Cuál es el recorrido de una petición?

**Respuesta corta:** Navegador → `config/urls.py` → `urls.py` de la app → vista →
formulario o servicio → modelo/ORM → base de datos → plantilla → respuesta. Por
ejemplo, en el registro: `config/urls.py:49` llama a `usuarios/urls.py:13`, que
ejecuta `usuarios/views.py:110`; el formulario está en `usuarios/forms.py:69` y el
modelo en `usuarios/models.py:77`.

**Evidencia:** `config/urls.py:49`, `usuarios/urls.py:13`, `usuarios/views.py:110`,
`usuarios/forms.py:69`, `usuarios/models.py:77`.

### Pregunta 3 — ¿Qué diferencia hay entre proyecto, app, modelo, vista y plantilla?

**Respuesta corta:** El proyecto es la configuración global; la app es una oficina
con una responsabilidad; el modelo representa una tabla; la vista coordina la
petición; la plantilla es el HTML que ve el usuario. Es la misma idea de MVC,
pero Django la llama MTV.

**Evidencia:** `config/settings.py:39-61`, `config/settings.py:80-94`,
`usuarios/models.py:77`, `usuarios/views.py:48`.

### Pregunta 4 — ¿Qué es el ORM y para qué sirven las migraciones?

**Respuesta corta:** El ORM traduce objetos Python a tablas SQL, así no se escribe
SQL a mano. Las migraciones son los planos versionados de esos cambios:
`makemigrations` crea el archivo y `migrate` lo aplica. Si el modelo cambia y no
hay migración, la base queda desactualizada.

**Evidencia:** `usuarios/models.py:54-74`, `usuarios/migrations/0001_initial.py`,
`README.md:210-211`.

### Pregunta 5 — ¿Dónde se valida un dato y qué pasa si alguien salta el HTML?

**Respuesta corta:** Se valida en tres capas: el formulario (`clean_*`,
`is_valid()`), el modelo (`clean()` y validadores) y la vista o servicio. Aunque
alguien modifique el HTML, el servidor vuelve a comprobar todo antes de guardar.
Si falla, se lanza `ValidationError` y se muestran los errores.

**Evidencia:** `usuarios/forms.py:192-215`, `usuarios/models.py:221-227`,
`solicitudes/models.py:182-227`, `config/validadores.py:1-6`.

### Pregunta 6 — ¿Cómo se demuestra el CRUD?

**Respuesta corta:** En anuncios se ve completo: listar los míos
(`anuncios/views.py:17`), crear (`:24`), editar (`:44`) y eliminar (`:77`), con
sus rutas en `anuncios/urls.py:9-12`. En solicitudes, el “create” está en
`solicitudes/servicios.py:48`, el “read” en `:211` y las actualizaciones de
estado en `:71-208`.

**Evidencia:** `anuncios/urls.py:9-12`, `anuncios/views.py:17-77`,
`solicitudes/servicios.py:48-213`.

### Pregunta 7 — ¿Cómo se controla quién puede hacer qué?

**Respuesta corta:** Con roles y permisos. `rol_requerido(...)` exige un rol y
`login_required` exige sesión; además, un trabajador con verificación distinta de
`APROBADO` no puede aceptar, rechazar, liberar ni finalizar. Esa regla está
centralizada en `usuarios/permisos.py` y se refuerza en los servicios.

**Evidencia:** `usuarios/permisos.py:16-21`, `:37-67`, `:70-81`,
`solicitudes/servicios.py:41-45`.

### Pregunta 8 — ¿Cómo funciona el login y el bloqueo por intentos?

**Respuesta corta:** El login es por correo y contraseña. Cada fallo suma un
intento; al llegar a 5, la cuenta se bloquea 15 minutos. También hay un límite
por IP para que no se pueda probar infinitas veces desde la misma conexión. Con
Google, el adaptador revisa el bloqueo temporal y el bloqueo manual antes de
dejar entrar. Si ya hay una sesión abierta, el login avisa y no cambia de cuenta.

**Evidencia:** `usuarios/views.py:48-107`, `usuarios/servicios.py:57-113`,
`usuarios/adaptadores.py:58-117`, `config/settings.py:325-330`.

### Pregunta 9 — ¿Cómo se protegen los archivos y las descargas?

**Respuesta corta:** Los documentos y selfies no se sirven como carpeta pública.
Se guardan cifrados con AES-GCM y se descargan por una vista que comprueba que
quien pide sea el dueño o un administrador. La respuesta lleva
`Content-Disposition: attachment`, `nosniff` y `Cache-Control: private, no-store`.

**Evidencia:** `usuarios/cifrado.py:28-42`, `usuarios/views.py:334-361`,
`config/settings.py:226-229`.

### Pregunta 10 — ¿Cómo se evita SQL injection, XSS y CSRF?

**Respuesta corta:** SQL injection se evita usando el ORM con filtros y
actualizaciones parametrizadas, sin concatenar SQL. XSS se evita porque Django
escapa las variables de las plantillas por defecto; cuando se pasa un valor a
JavaScript se usa `escapejs`. CSRF se evita con el middleware y el
`{% csrf_token %}` en cada formulario.

**Evidencia:** `solicitudes/servicios.py:78-80`, `config/settings.py:67`,
`templates/usuarios/login.html:53`, `templates/mensajeria/notificaciones.html:142-144`.

### Pregunta 11 — ¿Cómo funciona Face++ y qué pasa si falla?

**Respuesta corta:** Se envían el documento y la selfie a Face++, que devuelve una
similitud. Si es 75 % o más, se aprueba; si es menor, queda pendiente con el
motivo. Si no hay credenciales o el servicio no responde, **no se aprueba ni se
rechaza**: queda pendiente para revisión manual. Es un diseño *fail-safe*.

**Evidencia:** `usuarios/estrategias_verificacion.py:47-104`,
`usuarios/verificacion_facial.py:67-113`, `config/settings.py:248`.

### Pregunta 12 — ¿Cómo funciona la IA de urgencia y recomendación? ¿Es ChatGPT?

**Respuesta corta:** No es IA generativa ni un modelo de lenguaje. El clasificador
usa TF-IDF + regresión logística para etiquetar la urgencia como baja, media o
alta; si el modelo no está, usa reglas por palabras clave. El recomendador suma
pesos (categoría, distancia, calificación, experiencia, disponibilidad y premium)
y ordena a los mejores 3. Todo es local y explicable.

**Evidencia:** `recomendacion/clasificador.py:119-214`,
`recomendacion/motor.py:95-174`, `config/settings.py:266-274`.

### Pregunta 13 — ¿Cómo se exportan reportes sin riesgo?

**Respuesta corta:** Antes de escribir una celda de Excel o CSV, `texto_seguro`
antepone un apóstrofo si el texto empieza por `=`, `+`, `-` o `@`, para que no se
interprete como fórmula. En PDF se escapa el XML. Además, las exportaciones
tienen permisos y límite por minuto.

**Evidencia:** `config/exportacion.py:11-29`, `panel_admin/estadisticas.py:443-475`,
`solicitudes/historial.py:255-295`.

### Pregunta 14 — ¿Cómo sabes que funciona? ¿Qué son pruebas, mock y cobertura?

**Respuesta corta:** La suite automática ejecuta cientos de casos en una base
temporal y hoy reporta **725 pruebas OK**. Hay pruebas unitarias, de integración,
de permisos y de regresión. Un mock simula un servicio externo para no depender
de internet. La cobertura es el porcentaje de código ejecutado por las pruebas;
**no se midió**, así que no se debe afirmar un porcentaje.

**Evidencia:** `README.md:217`, `config/tests.py:38-80`,
`usuarios/test_verificacion_facial.py:76-79`, `usuarios/test_seguridad_sesion.py:34-193`.

### Pregunta 15 — ¿Qué falta para producción y qué no debes prometer?

**Respuesta corta:** Falta CI, caché compartida (Redis/Memcached), 2FA para
administradores, pasarela de pago real, monitoreo, backups y revisión de
retención de datos. Tampoco hay despliegue ni Docker en el repositorio. Sí está
preparado en la configuración: apagar `DEBUG`, definir `SECRET_KEY` y
`ALLOWED_HOSTS`, y usar HTTPS/HSTS, cookies seguras, archivos privados y pruebas.

**Evidencia:** `config/settings.py:27-36`, `:125-139`, `SEGURIDAD.md:181-227`,
`docs/GUIA_SUSTENTACION.md:2100-2121`.

---

## 3. Los 5 archivos para una hora de estudio

Si solo queda una hora, no intentes leer todo el proyecto. Lee estos cinco
archivos en este orden. La idea es entender el **mapa**, no memorizar cada línea.

| # | Archivo | Por qué es clave | Tiempo |
|---|---|---|---|
| 1 | `config/settings.py` | Es el reglamento: apps, middleware, base de datos, seguridad y reglas de negocio. | 10 min |
| 2 | `config/urls.py` | Es el mapa general: qué URL entra a qué app y dónde está el login de Google. | 8 min |
| 3 | `usuarios/models.py` | Define quién es un usuario, los roles, la verificación y los bloqueos. | 14 min |
| 4 | `solicitudes/models.py` | Define el corazón del negocio: la solicitud y su ciclo de vida. | 14 min |
| 5 | `solicitudes/servicios.py` | Contiene las reglas delicadas: aceptar, cancelar, finalizar y calificar. | 14 min |

### 3.1 `config/settings.py` (10 minutos)

Qué mirar y en qué orden:

1. **Apps instaladas** (`:39-61`): ahí se ve que Django, allauth y las apps del
   negocio están conectados.
2. **Middleware** (`:63-76`): sesión, CSRF, autenticación, caché de usuarios
   autenticados y cambio obligatorio de contraseña.
3. **Plantillas** (`:80-94`): `templates/` y el context processor de navegación.
4. **Base de datos** (`:99-118`): SQLite por defecto y MySQL si `DB_ENGINE=mysql`.
5. **Seguridad** (`:125-139`): HTTPS, HSTS, cookies, `nosniff`,
   `Referrer-Policy` y `X-Frame-Options`.
6. **Autenticación y Google** (`:147-191`): modelo de usuario, login por correo,
   claves de Google y adaptadores.
7. **Estáticos y archivos** (`:221-231`): `STATIC_ROOT`, `MEDIA_ROOT` y límites
   de subida.
8. **Reglas de negocio** (`:246-323`): comisión, umbral facial, pesos de
   recomendación, FCM y tareas.
9. **Seguridad de cuentas** (`:325-330`): 5 intentos, 15 minutos de bloqueo y
   vigencia del token de recuperación.

**Preguntas que te pueden hacer de este archivo:**

- ¿Dónde se registran las apps? → `INSTALLED_APPS`, `:39-61`.
- ¿Dónde se activa CSRF? → middleware, `:67`.
- ¿Qué pasa si `DEBUG=False` y falta `SECRET_KEY`? → el proyecto no arranca,
  `:28-34`.
- ¿Dónde se configura MySQL? → `:99-118`.

### 3.2 `config/urls.py` (8 minutos)

Qué mirar:

1. **Rutas de las apps** (`:14-19`): solicitudes, pagos, panel, anuncios,
   recomendaciones y verificación.
2. **Rutas cerradas de allauth** (`:20-42`): `/accounts/login/`,
   `/accounts/signup/` y `/accounts/password/reset/` redirigen a las pantallas
   propias. Solo queda habilitado Google.
3. **Callback de Google** (`:44`): `include("allauth.urls")` sigue resolviendo
   `/accounts/google/...`.
4. **Rutas propias** (`:47-49`): mensajería, seguridad y usuarios.
5. **Archivos públicos en desarrollo** (`:52-61`): solo imágenes de anuncios;
   documentos y selfies no se sirven por URL.

**Preguntas que te pueden hacer:**

- ¿Dónde está la ruta de login? → `usuarios/urls.py:11`, incluida desde
  `config/urls.py:49`.
- ¿Por qué `/accounts/login/` ya no funciona como antes? → porque redirige a
  `/login` (`config/urls.py:23-28`).
- ¿Google sigue funcionando? → sí, `config/urls.py:44` y
  `usuarios/views.py:70-75`.

### 3.3 `usuarios/models.py` (14 minutos)

Qué mirar:

1. **Roles** (`:41-45`) y **estados de verificación** (`:48-51`).
2. **`Usuario`** (`:77-189`): correo único, rol, estado, datos de contacto,
   documentos y campos de bloqueo.
3. **Propiedades de seguridad** (`:199-219`): `is_active`, `is_staff`,
   `es_trabajador`, `esta_verificado` y `bloqueo_temporal_activo`.
4. **`clean()`** (`:221-227`): normaliza y valida en el servidor.
5. **`Archivo`** (`:429`) y **`Verificacion`** (`:512`): documentos cifrados e
   intentos de verificación.
6. **`TokenRecuperacion`** (`:585`): enlace temporal de un solo uso.

**Preguntas que te pueden hacer:**

- ¿Por qué el correo es el identificador? → `USERNAME_FIELD = "correo"`,
  `:188-189`.
- ¿Qué diferencia hay entre `bloqueado` y `bloqueado_hasta`? → uno es manual y
  el otro temporal (`:175-182`).
- ¿Cómo se impide que un bloqueado entre? → `is_active` devuelve `False`,
  `:199-201`.

### 3.4 `solicitudes/models.py` (14 minutos)

Qué mirar:

1. **Categorías** (`:29-35`) y **precio por categoría** (`:38-76`).
2. **Estados** (`:97-103`) y **urgencia** (`:106-109`).
3. **`Solicitud`** (`:117-173`): descripción, zona, precio, coordenadas, estado,
   cliente, trabajador, calificación, evidencia y campos de IA.
4. **`clean()`** (`:182-227`): valida descripción, dirección, monto,
   coordenadas, calificación y textos.
5. **`Calificacion`** (`:230-239`): la nota detallada del servicio.

**Preguntas que te pueden hacer:**

- ¿Cuál es el ciclo de una solicitud? → `PENDIENTE → ACEPTADA → COMPLETADA`, con
  `CANCELADA`, `RECHAZADA` y `NO_ATENDIDA` como salidas (`:97-103`).
- ¿Dónde se guarda la urgencia? → `:167`.
- ¿Qué pasa si un dato no cumple? → `ValidationError`, `:182-227`.

### 3.5 `solicitudes/servicios.py` (14 minutos)

Qué mirar:

1. **`ErrorSolicitud`** (`:19`): error de negocio con mensaje para la persona.
2. **`crear_solicitud`** (`:48-68`): crea en estado `PENDIENTE`, genera el código
   y llama a la IA sin romper la creación si la IA falla.
3. **`aceptar`** (`:71-89`): actualización condicional; si dos aceptan, solo una
   gana.
4. **`rechazar`, `cancelar`, `liberar`** (`:92-145`): cada uno valida dueño y
   estado antes de cambiar.
5. **`finalizar_con_evidencia`** (`:155-172`): bloquea la fila con
   `select_for_update` y exige que siga `ACEPTADA`.
6. **`calificar`** (`:175-208`): solo el cliente, solo si está `COMPLETADA`, y
   solo una vez.

**Preguntas que te pueden hacer:**

- ¿Por qué la lógica no está en la vista? → para probarla sin navegador y no
  repetirla (`:19-208`).
- ¿Cómo se evita que dos trabajadores acepten la misma solicitud? →
  actualización condicional (`:78-85`).
- ¿Qué pasa si la IA falla al crear? → la solicitud se crea igual y se registra
  el error (`:61-66`).

### 3.6 Si te sobran 5 minutos

Hojea `usuarios/permisos.py:16-81`. Es corto y explica la regla más importante
para la demo: **un trabajador no aprobado no puede operar**, sin importar cómo
haya iniciado sesión.

---

## 4. Ruta de repaso en 60 minutos

| Minutos | Qué hacer |
|---|---|
| 0-10 | Leer `config/settings.py` con la lista de la sección 3.1. |
| 10-18 | Leer `config/urls.py` y ubicar login, Google y archivos públicos. |
| 18-32 | Leer `usuarios/models.py`: roles, verificación y bloqueos. |
| 32-46 | Leer `solicitudes/models.py`: estados, campos y validaciones. |
| 46-58 | Leer `solicitudes/servicios.py`: crear, aceptar, finalizar y calificar. |
| 58-60 | Leer `usuarios/permisos.py` y repetir la frase de la regla de trabajador. |

Si solo tienes 20 minutos: lee `config/urls.py`, `usuarios/models.py:41-219` y
`solicitudes/servicios.py:48-208`. Con eso puedes explicar el mapa, la identidad
y las reglas principales.

---

## 5. Chuleta de comandos

| Comando | Para qué | Referencia |
|---|---|---|
| `python manage.py runserver` | Levantar el servidor de desarrollo. | `README.md:218` |
| `python manage.py test` | Ejecutar toda la suite. | `README.md:217` |
| `python manage.py test usuarios.test_seguridad_sesion` | Ejecutar solo las pruebas de las correcciones de seguridad. | `usuarios/test_seguridad_sesion.py:34-193` |
| `python manage.py check` | Revisar configuración, rutas y modelos. | `README.md:334` |
| `DEBUG=False SECRET_KEY='...' python manage.py check --deploy` | Revisar la configuración de producción. | `README.md:334` |
| `python manage.py makemigrations --check --dry-run` | Verificar que no falten migraciones. | `README.md:335` |
| `python manage.py migrate` | Aplicar migraciones a la base. | `README.md:211` |
| `python manage.py collectstatic` | Copiar estáticos a `STATIC_ROOT`. | `config/settings.py:224` |
| `python manage.py seed` | Crear cuentas demo; solo con `DEBUG=True`. | `README.md:213`, `usuarios/management/commands/seed.py:129-133` |
| `python manage.py tareas_programadas` | Ejecutar tareas de reasignación, avisos y limpieza. | `README.md:229-231` |

---

## 6. Diez frases seguras para la sustentación

1. “Django usa el patrón MTV: modelo para los datos, plantilla para el HTML y
   vista para coordinar la petición.”
2. “La lógica delicada vive en `servicios.py`; la vista solo recibe y responde.”
3. “El ORM traduce objetos a SQL y las migraciones mantienen la base al día.”
4. “Todo dato se valida en el formulario y otra vez en el modelo; no confiamos en
   el navegador.”
5. “El acceso se controla por rol y, además, un trabajador debe estar aprobado.”
6. “Las contraseñas se guardan con hash; nunca se guarda la contraseña original.”
7. “Los documentos se cifran con AES-GCM y se descargan por una vista con
   permisos, no por una URL pública.”
8. “La IA de urgencia es local y explicable: TF-IDF + regresión logística, con
   respaldo por reglas.”
9. “Las pruebas corren en una base temporal y hoy son 725, todas en verde.”
10. “Para producción falta CI, caché compartida, 2FA, pasarela real, monitoreo y
    backups; no voy a prometer que ya está desplegado.”

---

## 7. Cierre: qué puedes defender y qué no

**Sí puedes defender con evidencia:**

- El proyecto arranca y pasa la suite completa (**725 pruebas OK**).
- Hay separación por apps, capa de servicios, validación en servidor y pruebas.
- Hay control de roles, bloqueo por intentos, login con Google y verificación de
  trabajadores.
- Los archivos sensibles están cifrados y se descargan con permisos.
- La configuración de producción exige HTTPS, cookies seguras y `DEBUG=False`.
- La IA es local, explicable y tiene un plan B si el modelo falta.

**No debes prometer:**

- Que hay CI automatizado: no lo hay.
- Que la cobertura es de un porcentaje: no se midió.
- Que el pago es real: es simulado.
- Que hay 2FA: no está implementado.
- Que hay monitoreo o alertas: no están configurados.
- Que MySQL ya se probó: solo se leyó la configuración.
- Que la caché sirve para varios servidores: hoy es local.

**Si te preguntan “¿qué mejorarías primero?”**, una respuesta honesta es:
“Primero CI y caché compartida; después 2FA para administradores y una pasarela
de pago real con webhooks firmados. También mediría cobertura y agregaría
monitoreo antes de abrir al público.”

---

> **Fin de la guía.** Si quieres, el siguiente paso puede ser un resumen de una
> página para imprimir, un guion de demo de 10 minutos o un simulacro de
> preguntas con respuestas más cortas.
