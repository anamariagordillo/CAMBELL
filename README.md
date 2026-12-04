# Cambell (version Django) - Fases 1 y 2, auditoria y requisitos nuevos

Migracion de Cambell de Java/Spring Boot a Python/Django. Usa el diseno y las reglas
de la version mas reciente del proyecto (la que corre en el puerto 8080).

Esta rama (`revision-seguridad`) añade la auditoria de seguridad y los 13 requisitos
nuevos. No se ha hecho push: todos los commits son locales.

## Que incluye la fase 1
- Proyecto Django con configuracion por `.env` (SQLite por defecto, MySQL/MariaDB opcional).
- Diseno real de Cambell: tema claro/oscuro, inicio, login con carrusel, barras de navegacion por rol.
- Usuario propio con login por correo y 4 roles (CLIENTE, TRABAJADOR, ADMINISTRADOR, ALIADO_COMERCIAL).
- Registro en tres pasos para cliente, trabajador y aliado comercial, con terminos y habeas data,
  confirmacion de contrasena y validacion de archivos (extension y tipo).
- 15 modelos de la version Java, repartidos en apps (usuarios, solicitudes, pagos, mensajeria,
  anuncios, seguridad). Incluye el nuevo `DispositivoNotificacion` (tokens FCM).
- Catalogo de 12 localidades y 60 barrios de Bogota.
- Panel de gestion de Django en `/django-admin/` (solo rol ADMINISTRADOR).
- Pruebas automaticas de cada fase (`python manage.py test`).

## Fase 1A: autenticacion y cuenta
- Recuperar y restablecer contrasena con token de un solo uso.
- Cambiar contrasena y cambio obligatorio si no cumple la politica vigente.
- Bloqueo temporal por intentos fallidos (5 intentos / 15 minutos, configurable).
- Mi perfil, editar datos, cobertura del trabajador y desactivar cuenta.

## Fase 1B: modelos agregados
- `Horario`: bloques de disponibilidad semanal del trabajador (dia, hora de inicio,
  hora de fin y si esta activo). Complementa `CoberturaTrabajador`, que conserva la
  ventana general. Cubre la historia HU-T10.
- `Archivo`: registro general de archivos sensibles con nombre original, tipo MIME,
  tamano, hash SHA-256, version, vigencia y marca de cifrado. Es la base para cifrar,
  limpiar y versionar archivos (HU-S21, HU-S22 y HU-S23). Se mantiene
  `DocumentoVersion` como historial especifico del documento y la selfie.
- `Verificacion`: expediente de cada intento de verificacion de identidad, con estado,
  origen (automatica o manual), porcentaje de coincidencia, archivos, motivo, revisor
  y fechas. Cubre HU-T04, HU-T05, HU-A01 y HU-S10. `Usuario.estado_verificacion`
  sigue siendo el estado actual; `Verificacion` conserva el historial.
- `Trabajo`: no se crea como modelo. Un trabajo es una `Solicitud` con trabajador
  asignado; el historial laboral se consulta filtrando `Solicitud` por trabajador,
  estado y fecha. Asi no se duplica la misma informacion en dos tablas.

## Fase 1C: CRUD y pantallas
- Mensajeria: chat por solicitud entre cliente y trabajador, con aviso automatico a la
  contraparte; bandeja de notificaciones con filtros por tipo, paginacion, marcar como
  leida, marcar todas y eliminar.
- Anuncios del aliado comercial: listar, publicar, editar y eliminar. Toda edicion
  vuelve a estado `PENDIENTE` y el administrador aprueba o rechaza con motivo.
- Suscripcion premium simulada del trabajador: contratar, ver vencimiento y cancelar la
  renovacion automatica. El costo y la probabilidad de aprobacion se configuran en
  `.env`; por defecto el pago siempre se aprueba.
- Reportes de seguridad: el cliente reporta al trabajador y el trabajador al cliente
  dentro de una solicitud. El administrador puede bloquear al reportado o descartar el
  reporte.
- Verificacion: reintento con documento y selfie, y actualizacion de documento
  renovado. Ambos quedan `PENDIENTE` y registran un `Verificacion` y sus `Archivo`.
  La comparacion facial automatica se agrego en la Fase 1D (patron Strategy).
- Panel del administrador: moderacion de anuncios, reembolsos simulados de pagos
  completados y bandeja de reportes de seguridad. Las estadisticas se agregaron en la 1E.
- El aliado comercial ahora entra directo a `/anuncios/mios` al iniciar sesion.

## Fase 1D: patrones y tareas programadas
- **Strategy** para la verificacion de identidad (`usuarios/estrategias_verificacion.py`):
  - `VerificacionFacePlusPlus` compara documento y selfie con la API de Face++ y
    devuelve un porcentaje. Solo se usa si `FACEPP_API_KEY` y `FACEPP_API_SECRET`
    estan definidos; no es obligatoria.
  - `VerificacionManual` es la estrategia por defecto: deja el intento `PENDIENTE`
    para que un administrador lo revise. El proyecto funciona sin APIs externas.
  - `usuarios/verificacion_facial.py` aplica el umbral (`UMBRAL_VERIFICACION_FACIAL`),
    actualiza `Usuario.estado_verificacion` y guarda el expediente `Verificacion` con
    sus `Archivo`. El registro de trabajador y el reintento ya lo usan.
- **Observer** (`solicitudes/observadores.py`): al crearse o reasignarse una solicitud
  se avisa a los trabajadores aprobados y disponibles cuya cobertura encaja, ordenados
  del mas cercano al mas lejano. Tambien avisa al cliente cuando la aceptan o completan,
  y recalcula el promedio del trabajador al calificar.
- **Cobertura** (`usuarios/cobertura.py`): disponibilidad, horario (bloques de `Horario`
  o ventana general), especialidad, localidad y radio con distancia Haversine (km).
  Es la base que reutilizara el motor de recomendacion de la Fase 2.
- **Suscripcion y pagos**: renovacion automatica de suscripciones vencidas, aviso de las
  proximas a vencer y transferencia simulada de los netos a los trabajadores.
- **9 trabajos programados** (`tareas/trabajos.py`, app `tareas`): reasignar, cerrar no
  atendidas, avisar documentos, suspender cuentas reportadas, recordar calificaciones,
  renovar suscripciones, avisar suscripciones, transferir pagos y limpiar archivos.
  La limpieza borra solo archivos fisicos obsoletos y nunca uno que use un perfil.
- Se ejecutan sin Celery, con el comando `tareas_programadas`.

## Fase 1E: reporte multicriterio y estadisticas
- Pantalla `/admin/estadisticas` (nombre de URL `panel_admin:estadisticas`) con
  filtros combinables por rol, estado de solicitud, estado de pago y rango de fechas
  (`desde`/`hasta`). Los filtros se pueden limpiar sin perder la pantalla.
- Catorce tarjetas con los mismos indicadores del reporte Java: usuarios, clientes,
  trabajadores, aliados, solicitudes por estado, pagos, ingresos brutos, comision,
  anuncios pendientes y reportes en revision.
- Graficas de solicitudes por estado, usuarios por rol y serie mensual de solicitudes
  e ingresos. Si Chart.js (CDN) no carga, la pantalla sigue mostrando las tablas con
  los mismos datos.
- Exportacion a PDF (`/admin/estadisticas/exportar/pdf`) con marca, filtros,
  indicadores, solicitudes por estado, usuarios por rol y serie mensual.
- Exportacion a Excel (`/admin/estadisticas/exportar/excel`) con hoja `Resumen`
  (indicadores y serie mensual) y hoja `Detalle solicitudes` (una fila por solicitud
  filtrada). Ambas exportaciones conservan los filtros de la pantalla.
- Reglas de fechas: usuarios por `fecha_registro`; solicitudes y anuncios por
  `fecha_creacion`; pagos por `fecha_pago`; reportes por `fecha`. Sin filtro de estado
  de pago solo se usan los pagos `COMPLETADO` para ingresos y comision (si se filtra un
  estado, se respeta ese estado, igual que en Java).
- Codigo en `panel_admin/estadisticas.py`; pruebas en
  `panel_admin/test_estadisticas.py` (calculos, filtros, permisos, PDF, Excel y errores).

## Fase 2: motor de recomendacion y cierre de pendientes

### Motor de recomendacion
App nueva `recomendacion` con dos piezas independientes:

- **Clasificador de urgencia** (`recomendacion/clasificador.py`): TF-IDF + regresion
  logistica de scikit-learn. Aprende del corpus inicial y de las solicitudes reales de la
  base de datos. El modelo se guarda con `joblib` y, si no existe, se usan reglas por
  palabras clave. Tambien genera un resumen corto (`resumen_ia`) sin servicios de IA de pago.
- **Motor de puntaje** (`recomendacion/motor.py`): primero descarta con
  `usuarios/cobertura.py` a quien no esta aprobado, no esta disponible o no cubre la zona.
  Despues puntua de 0 a 100 con seis criterios configurables en `.env`:

  | Criterio | Peso por defecto |
  |---|---:|
  | Especialidad | 30 |
  | Distancia (Haversine) | 25 |
  | Calificacion | 20 |
  | Experiencia | 10 |
  | Disponibilidad inmediata | 10 |
  | Suscripcion premium | 5 |

  Se guardan las 3 mejores coincidencias en `RecomendacionIA` (posicion, puntaje,
  distancia y motivos). Al crear una solicitud se clasifica la urgencia y se calculan las
  recomendaciones; el cliente las ve en "Ver trabajadores recomendados" y puede actualizarlas.
- Comandos:
  - `python manage.py entrenar_clasificador [--sin-base-de-datos] [--probar]`
  - `python manage.py seed_recomendaciones [--entrenar]`

### Antecedentes
`usuarios/antecedentes.py` consulta el servicio configurado en `ANTECEDENTES_API_URL`
al reintentar la verificacion. Si la URL esta vacia o el servicio falla, **no se llama a
internet**: se guarda `PENDIENTE` en `Usuario.antecedentes` para revision manual. El
resultado y la fecha se muestran en la pantalla de verificaciones del administrador.

### Cifrado de archivos
`usuarios/cifrado.py` cifra con AES-GCM (`cryptography`, sin servicios en la nube) y guarda
una copia `.enc`; `Archivo.archivo` apunta a esa copia. El documento original del perfil se
conserva porque lo sigue usando la verificacion facial. Los archivos se descargan solo por
la vista protegida `usuarios:archivo` (dueno o administrador) y con `Cache-Control: no-store`.
Para cifrar registros antiguos: `python manage.py cifrar_archivos`.

### Notificaciones push (FCM)
`mensajeria/push.py` envia la notificacion a los tokens de `DispositivoNotificacion` cuando
se crea una notificacion en la bandeja. Es **opcional**: sin configuracion la bandeja sigue
funcionando igual y no se hace ninguna llamada externa.

Para activarlo se necesitan tres piezas:

1. El paquete `firebase-admin` (ya esta en `requirements.txt`).
2. La cuenta de servicio de Firebase en un JSON privado. Se configura con
   `FCM_CREDENCIALES` (ruta absoluta o relativa a la raiz). El archivo **no se sube a Git**.
3. La configuracion publica de la app Web en `.env`:
   `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID`,
   `FIREBASE_STORAGE_BUCKET`, `FIREBASE_MESSAGING_SENDER_ID`, `FIREBASE_APP_ID`
   y `FCM_VAPID_PUBLIC_KEY`.

Con todo eso y `FCM_HABILITADO=True`, la bandeja `/notificaciones` muestra el boton
"Activar notificaciones". El navegador registra el dispositivo en
`notificaciones/push/registrar` y Django sirve el service worker en
`/firebase-messaging-sw.js` (Firebase exige que este en la raiz del dominio).
Para desactivarlo en el navegador actual: `notificaciones/push/desactivar`.

### Comprobar las APIs antes de usarlas
```bash
# Face++, antecedentes y credenciales de FCM (no muestra secretos)
python manage.py probar_apis

# Probar la comparacion facial con dos imagenes reales
python manage.py probar_apis --documento ruta/documento.jpg --selfie ruta/selfie.jpg
```
El comando indica que esta configurado, si la API responde y si detecto rostros. Nunca
imprime las claves.

### Simulador local de antecedentes
El proyecto Java esperaba el servicio en `http://localhost:9080/antecedentes/api/consulta`.
Si no lo tienes levantado, puedes usar el simulador solo para desarrollo:
```bash
python manage.py simular_antecedentes
# en otra terminal
python manage.py probar_apis
```
Responde siempre `LIMPIO`. No consulta bases reales ni reemplaza al proveedor de
antecedentes en produccion.

### Pruebas de la fase
- `recomendacion/tests.py`: clasificador, pesos, Haversine, top 3, permisos, vistas y seed.
- `usuarios/test_antecedentes.py`: API ausente, respuesta valida, error y truncado.
- `usuarios/test_cifrado.py`: cifrado/descifrado, deteccion de alteraciones, comando y descarga.
- `usuarios/test_apis.py`: diagnostico de APIs y simulador de antecedentes.
- `mensajeria/test_push.py`: tokens, envio simulado de FCM, service worker y activacion desde la bandeja.

## Puesta en marcha (macOS, Terminal)
```bash
cd CAMBELL
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env

python manage.py makemigrations usuarios solicitudes pagos mensajeria anuncios seguridad recomendacion
python manage.py migrate
python manage.py crear_admin
python manage.py seed
python manage.py entrenar_clasificador --probar
python manage.py seed_recomendaciones
python manage.py tareas_programadas --listar
python manage.py test
python manage.py runserver
```
Abre http://127.0.0.1:8000/  (la version Java usa el 8080; esta usa el 8000).
Si un comando muestra un error, copia el mensaje completo.

### Tareas programadas en produccion
En Java corrian con `@Scheduled`; aqui se ejecutan con el comando y se programan con
`cron` (o el Programador de tareas de Windows). Ejemplo para cada hora y una vez al dia:

```cron
# Reasignar solicitudes sin respuesta cada hora
30 * * * * cd /ruta/a/CAMBELL && .venv/bin/python manage.py tareas_programadas --tarea reasignar
# Documentos, suscripciones y limpieza: todos los dias a las 06:00
0 6 * * * cd /ruta/a/CAMBELL && .venv/bin/python manage.py tareas_programadas
```

Sin `--tarea` se ejecutan las 9 tareas. Los umbrales y horarios se configuran en `.env`.

## Barra de navegacion que se completa sola
`usuarios/contexto.py` define los enlaces de cada rol por NOMBRE de URL. Si la pantalla aun
no existe, el enlace no aparece; al crearla aparece sin tocar nada mas.
Nombres de las pantallas por rol:
- Cliente: solicitudes:nueva, solicitudes:mis_solicitudes, solicitudes:historial_cliente,
  pagos:metodos, pagos:historial, mensajeria:notificaciones
- Trabajador: solicitudes:disponibles, solicitudes:mis_trabajos, solicitudes:historial_trabajos,
  pagos:ingresos, usuarios:cobertura, pagos:suscripcion, mensajeria:notificaciones
- Aliado: anuncios:mios
- Administrador: panel_admin:verificaciones, usuarios, reportes, reembolsos, anuncios, estadisticas

## Cambios respecto a la version Java
- La contrasena del administrador ya no esta fija en el codigo: se pide con `crear_admin`.
- Los documentos, selfies y documentos legales NO se sirven por URL publica (en Java `/uploads/**`
  era publico). Solo las imagenes de anuncios son publicas. Se descargan por la vista protegida
  `usuarios:archivo`, que descifra el archivo en memoria y valida dueno o administrador.
- Dinero con `DecimalField` en vez de `Double`; fechas con zona horaria America/Bogota.
- El panel de Django queda en `/django-admin/` para dejar `/admin/...` libre para tus pantallas.
- El correo se guarda y se compara en minusculas.
- En el registro, los campos opcionales (barrio, tarifa, descripcion) ya no se vuelven obligatorios
  en el navegador (en Java el script los marcaba como `required`).
- Si el servidor devuelve errores, el formulario vuelve al paso 1 y pide escribir otra vez la
  contrasena (antes quedaba en un paso oculto con un campo obligatorio vacio).
- Nuevos campos para la IA de recomendacion en `Solicitud`: `urgencia`, `resumen_ia`, `confianza_ia`.

## Requisitos nuevos (auditoria de seguridad)

Se implementaron las 13 historias nuevas pedidas. El inventario queda en **86 historias
activas**: 75 del inventario original + 13 nuevas - 2 retiradas. `HU-C03` queda absorbida
por `HU-C14` y `HU-T14` por `HU-T21`. No existe el rol "Postulante": el trabajador se
asigna directamente en `Solicitud.trabajador`.

| HU | Que hace | Codigo principal |
| --- | --- | --- |
| HU-U06 | Errores visibles y validacion en vivo, campo por campo | `static/js/validacion.js`, `usuarios/_errores.html` |
| HU-U07 | Medidor de fortaleza de contrasena en vivo | `usuarios/_fortaleza.html` |
| HU-U08 | Diseno responsive y accesible (salto al contenido, foco visible) | `templates/base.html`, `static/css/estilos.css` |
| HU-U09 | Foto de perfil: obligatoria para trabajador, opcional para los demas, con vista previa y recorte | `usuarios/forms.py`, `static/js/foto_perfil.js` |
| HU-U10 | Asistente flotante con preguntas frecuentes | `templates/_ayuda.html`, `static/js/ayuda.js` |
| HU-C14 | Autocompletado de direccion por zona y marcador arrastrable (absorbe HU-C03) | `templates/solicitudes/nueva.html`, `usuarios/cobertura.py` |
| HU-C15 | Precio minimo y rango sugerido por categoria | `solicitudes/precios.py`, `PrecioCategoria` |
| HU-C16 | Respuestas rapidas en el chat del cliente | `mensajeria/respuestas.py`, `templates/mensajeria/chat.html` |
| HU-C17 | PDF del historial del cliente | `solicitudes/historial.py` |
| HU-T20 | Respuestas rapidas en el chat del trabajador | `mensajeria/respuestas.py` |
| HU-T21 | PDF del historial del trabajador (absorbe HU-T14) | `solicitudes/historial.py` |
| HU-A12 | El administrador configura precios por categoria | `/django-admin/` (`PrecioCategoria`) |
| HU-S24 | Aviso y alternativa si falla el mapa | `avisoMapa`, `btnUbicacionAproximada` en `nueva.html` |

Ademas, sin ser HU nueva: el formulario de solicitud tiene 3 pasos guiados, la descripcion
pide al menos 40 caracteres y la foto del trabajador aparece en "Mis solicitudes" y en
el chat. La foto se sirve siempre por la vista protegida `usuarios:foto_perfil`.

Pruebas de esta fase:
- `usuarios/test_requisitos_u.py`: validacion en vivo, fortaleza, foto y asistente.
- `solicitudes/test_requisitos_c.py`: pasos, zonas, precios por categoria y mapa.
- `mensajeria/test_respuestas_rapidas.py`: respuestas rapidas por rol.
- `solicitudes/test_historial_pdf.py`: PDF, filtros, permisos y limite de descargas.

## Bloques 1 a 6 (auditoria final)

Resumen por bloque (commits locales en `revision-seguridad`, sin push):

| Bloque | Commit | Archivos principales | Que se verifico |
| --- | --- | --- | --- |
| 1 | `bf8d937` | `config/settings.py`, `templates/usuarios/registro.html`, `static/js/validacion.js` | Mapa sin 403, confirmacion de contrasena, avisos de red/servidor y fortaleza en vivo. |
| 2 | `e8d5cce` | `static/css/estilos.css`, plantillas de registro/solicitud/chat | Sin scroll horizontal a 320 px, CTA unica, progreso y estados de carga. |
| 3 | `0e2ec0d` | `templates/solicitudes/nueva.html`, `static/css/estilos.css`, `solicitudes/test_solicitud_mejoras.py` | Contador de 40 caracteres, ejemplos, sugerencias por barrio, arrastre y geolocalizacion, validacion de zona. |
| 4 | `02cfaed` | `usuarios/validadores.py`, `usuarios/forms.py`, `usuarios/models.py`, `static/js/foto_perfil.js`, `usuarios/test_foto_y_fortaleza.py` | Solo JPG/PNG/WebP de hasta 5 MB, recorte a cuadro, foto obligatoria para trabajador y fortaleza de cuatro niveles. |
| 5 | `43170d8` | `mensajeria/respuestas.py`, `templates/_ayuda.html`, `usuarios/test_ayuda_faq.py` | Frases exactas en el chat y FAQ de solicitar, verificar, pagos, recuperar clave y fallos. |
| 6 | este bloque | `solicitudes/historial.py`, `solicitudes/test_historial_pdf.py` | PDF con logo vectorial, titular y correo, fecha de generacion, tabla y filtros por rango. |

**Dependencias nuevas:** ninguna. Se reutilizan Django, ReportLab y Pillow ya
presentes en `requirements.txt`. Leaflet y los tiles de OpenStreetMap se sirven
sin claves de API.

**Variables de entorno nuevas:** ninguna. Las ya documentadas en `.env.example`
siguen siendo las unicas necesarias (`SECRET_KEY`, `DEBUG`, base de datos y,
si se usa verificacion facial o push, las claves de Face++ y Firebase). Los
limites `ZONA_RADIO_KM`, `DESCRIPCION_MINIMA`, `MAX_FILAS_EXPORTACION` y
`EXPORTACIONES_POR_MINUTO` son constantes de codigo, no secretos.

**Como probar cada punto:**

1. `python manage.py test` (673 pruebas) y `python manage.py check`.
2. Registro: abrir `/registro`, dejar "Confirmar contrasena" vacia y escribir
   solo 8 caracteres: cada campo muestra su error; escribir 10+ con mayuscula,
   minuscula, numero y simbolo muestra "Excelente".
3. Solicitud: entrar a `/solicitudes/nueva` con `cliente@cambell.com` /
   `Cliente1234!`; pulsar un ejemplo de descripcion, elegir Chapinero/Marly,
   arrastrar el marcador y usar "Usar mi ubicacion actual". El punto fuera de
   10 km muestra un aviso antes de continuar.
4. Perfil: `/perfil/editar`, subir un JPG/PNG/WebP grande: se ve la vista previa
   recortada; un GIF o PDF se rechaza con mensaje junto al campo.
5. Chat y FAQ: en `/solicitudes/1/mensajes` estan las cuatro respuestas rapidas;
   el boton "?" abre la FAQ en cualquier pagina, con "Hablar con soporte".
6. Historial: `/mis-solicitudes/historial`, filtrar por `desde`/`hasta` y pulsar
   "Descargar PDF": el documento trae logo, datos del titular, fecha, tabla y
   solo las filas del rango elegido.
7. Seguridad: `DEBUG=False python manage.py check --deploy`,
   `python manage.py makemigrations --check --dry-run`,
   `bandit -q -r anuncios config mensajeria pagos panel_admin recomendacion seguridad solicitudes tareas usuarios`,
   `pip-audit --local` y `pip-audit -r requirements.txt`.

**Decisiones ambiguas:** la direccion sugerida se calcula a partir de las
coordenadas del barrio del catalogo (no hay geocodificador gratuito
configurado); el radio de cobertura es 10 km; el logo del PDF es vectorial para
no depender de archivos externos; las respuestas rapidas se reparten por rol;
y no existe pantalla de prueba que retirar (solo comandos CLI de demostracion).

## Pendientes reales
El codigo de las fases 1 y 2 esta completo y funciona sin servicios externos obligatorios.
Las APIs externas ya estan integradas; solo falta validarlas con datos reales:

- Face++: las credenciales ya se leen de `.env`. Falta probar con un documento y una selfie
  reales que contengan rostros (`probar_apis --documento ... --selfie ...`). Si la API no
  detecta un rostro, el intento queda `PENDIENTE` para revision manual; nunca se rechaza solo.
- Antecedentes: `.env` apunta al servicio local `http://localhost:9080/antecedentes/api/consulta`.
  En produccion se debe cambiar a la URL del proveedor real. Para desarrollo existe
  `python manage.py simular_antecedentes`.
- FCM: la cuenta de servicio y la configuracion Web ya estan listas y validadas contra Google.
  La prueba final requiere abrir `/notificaciones` en un navegador, activar las notificaciones
  y confirmar que llega un push.
- Pasar a MySQL/MariaDB si se necesita produccion (`DB_ENGINE=mysql` en `.env`).
- La "pantalla de prueba" que menciono el equipo no aparece en el repositorio: no hay ruta,
  vista ni plantilla con ese nombre. Si se indica la URL exacta se retira.
- Hay media queries, foco visible y diseno adaptable en las pantallas nuevas; falta una
  revision visual final en movil/tablet del resto de pantallas heredadas.
