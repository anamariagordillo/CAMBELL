# Seguridad y robustez de Cambell

Documento de cierre de la revisión de seguridad. Resume los hallazgos, las
correcciones aplicadas, las verificaciones ejecutadas y lo que queda pendiente.

- **Rama:** `revision-seguridad` (los cambios están en commits locales; no se hizo push).
- **Alcance:** configuración, autenticación y sesiones, autorización/IDOR,
  inyección/XSS/Excel, archivos subidos, datos sensibles, pagos y concurrencia,
  robustez, motor de recomendación y dependencias/despliegue.
- **Regla respetada:** no se cambiaron reglas de negocio ni la apariencia; solo
  controles de seguridad y robustez.
- **Fecha de cierre:** 18/11/2026.

## 1. Resultado general

| Verificación | Resultado |
| --- | --- |
| Suite de pruebas | **673 pruebas OK** |
| `python manage.py check --deploy` (DEBUG=False, SECRET_KEY larga) | **Sin advertencias** |
| `bandit` (código de la aplicación) | **0 hallazgos MEDIUM/HIGH**; solo LOW revisados y aceptados |
| `pip-audit --local` | **Sin vulnerabilidades conocidas** |
| `pip-audit -r requirements.txt` | **Sin vulnerabilidades conocidas** |

Las pruebas se ejecutaron antes y después de cada lote. La línea base era de 455
pruebas; al final quedaron 673 (incluye las mejoras de los bloques 1 a 6).

## 2. Cómo reproducir las verificaciones

```bash
cd CAMBELL
source .venv/bin/activate

# Suite completa
python manage.py test

# Configuración de despliegue (no usa el DEBUG del .env)
DEBUG=False \
SECRET_KEY='una-clave-larga-de-mas-de-50-caracteres-para-probar-1234567890' \
python manage.py check --deploy

# Análisis estático
bandit -q -r anuncios config mensajeria pagos panel_admin recomendacion seguridad solicitudes tareas usuarios

# Dependencias instaladas y declaradas
pip-audit --local
pip-audit -r requirements.txt
```

`bandit` y `pip-audit` son herramientas de desarrollo: **no** se agregaron a
`requirements.txt` porque la aplicación no las necesita en ejecución.

## 3. Hallazgos corregidos

### 3.1 Crítica

- **C-01 — `seed` podía ejecutarse en producción y resetear cuentas.**
  Ahora aborta si `DEBUG=False`, usa `get_or_create` y no cambia contraseñas,
  roles, bloqueos ni verificaciones de cuentas existentes.
  Commit: `3fa1b4e`.

### 3.2 Altas

- **A-01/A-02 — Inyección de fórmulas en CSV/Excel.**
  `config/exportacion.py::texto_seguro()` antepone un apóstrofo a los textos que
  empiezan por `=`, `+`, `-` o `@`. Se aplica en los reportes de pagos y en las
  exportaciones del panel administrador.
  Commit: `70cbcc6`.
- **A-03 — Archivos subidos sin validar su contenido real.**
  `validar_archivo()` revisa firma, tipo real con Pillow, dimensiones, MIME,
  extensión y tamaño. Está conectado en registro, verificación de identidad,
  finalización de servicios y anuncios.
  Commit: `c15cb89`.
- **A-04 — Descripción de solicitudes sin límite.**
  `MAX_DESCRIPCION = 2000`, migración `0003`, truncado al clasificar y pruebas.
  Commit: `3d9a55a`.
- **A-05 — `DEBUG` activo por defecto.**
  Ahora es `False` por defecto; `.env.example` documenta el valor y una prueba
  por subproceso lo verifica.
  Commit: `3fec52f`.

### 3.3 Medias

- **M-01 — Transporte y cookies.** HTTPS obligatorio, cookies `Secure`, HSTS,
  `nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` (bloque 1: envía solo el origen para que OSM acepte los tiles, sin ruta ni datos) y `X-Frame-Options: DENY` fuera de
  desarrollo. `SECURE_PROXY_SSL_HEADER` solo se activa de forma explícita.
  Commit: `ab6a094`.
- **M-02 — Fuerza bruta distribuida por cuenta.** Límite de intentos fallidos
  por IP (`MAX_INTENTOS_LOGIN_IP`, `MINUTOS_BLOQUEO_LOGIN_IP`).
  Commit: `0f3500d`.
- **M-03 — Suscripción premium para roles indebidos.** Solo `TRABAJADOR` puede
  contratarla, tanto en el servicio como en las vistas.
  Commit: `92a0d5a`.
- **M-04 — Pagos y renovaciones duplicadas por concurrencia.**
  `select_for_update`, updates condicionales e idempotencia en transferencias y
  renovaciones. Commit: `e8100b6`.
- **M-05 — Reembolso no atómico.** Transacción con `select_for_update` y manejo
  de `IntegrityError`. Commit: `81d648f`.
- **M-06 — Transiciones de estado de solicitudes.** Updates condicionales y
  `finalizar_con_evidencia` atómico para evitar carreras y dobles cierres.
  Commit: `4ab63c8`.
- **M-07 — Calificaciones duplicadas o inconsistentes.** Cálculo atómico,
  validación robusta y guardado del modelo `Calificacion`.
  Commit: `41e57bf`.
- **M-08 — Abuso de regeneración de recomendaciones.** Límite por usuario y
  minuto (`RECOMENDACION_REGENERACIONES_POR_MINUTO`).
  Commit: `8bbeb5b`.
- **M-09 — Modelo de IA manipulable.** El `.joblib` se firma con HMAC-SHA256
  usando `CLAVE_CIFRADO`. Sin firma válida no se carga y se usan las reglas.
  Commit: `4987954`.
- **M-10 — Tokens push sin control.** Validación de alfabeto y tamaño, máximo por
  usuario y un token no puede pertenecer a dos cuentas.
  Commit: `7275021`.
- **M-11 — Tokens de recuperación en claro en la base.** Se guarda solo su hash
  SHA-256; los enlaces anteriores quedaron invalidados.
  Commit: `c8ed37a`.
- **M-12 — Descarga de archivos sin cabecera segura.** Se sirven como `attachment`
  con `Content-Disposition` construido por Django, resistente a comillas y saltos
  de línea. Commit: `43e771d`.
- **M-13 — Exportaciones sin límite.** Máximo por minuto y por usuario, tope de
  filas (`MAX_FILAS_EXPORTACION`) y aviso visible de recorte.
  Commit: `5918752`.
- **M-14 — Contraseñas débiles.** Se activaron los validadores estándar de Django
  (longitud, contraseñas comunes y solo numéricas) además de la política propia,
  en registro, recuperación y cambio. Commit: `6a81cc4`.

### 3.4 Bajas

- **B-01 — Formulario de admin con `fields = "__all__"`.** Se listaron los campos
  permitidos y, para administradores que no sean superusuarios, `rol`,
  `is_superuser`, `groups` y `user_permissions` quedan de solo lectura.
  Commit: `e5badce`.
- **B-02 — Visor de archivos del admin sin `Content-Disposition`.** Se agregó la
  cabecera segura y `Cross-Origin-Resource-Policy: same-origin`.
  Commit: `5a1859f`.
- **B-03 — Archivos físicos huérfanos al borrar registros.** Señales
  `post_delete` eliminan el archivo si ya nadie lo referencia (perfil, `Archivo`
  o `DocumentoVersion`). Commit: `178f4d0`.
- **B-04 — Enumeración de cuentas en el registro.** Los mensajes ya no confirman
  que un correo, teléfono, documento o NIT existe; invitan a iniciar sesión o
  recuperar la contraseña. Commit: `9d3e496`.
- **B-05 — Recuperación de contraseña sin límite.** Máximo por IP y hora
  (`RECUPERACIONES_PASSWORD_POR_HORA`) y mensaje visible al superarlo.
  Commits: `c0c09b5`, `8d09927`.
- **B-06 — URLs externas con esquema arbitrario.** `config/urls_externas.py`
  acepta solo `http`/`https` con host; se usa en antecedentes y Face++.
  Commits: `19e20a1`, `55fe961`.
- **B-07 — Dependencias con versiones abiertas.** `requirements.txt` fija las
  versiones exactas probadas y auditadas. Commit: `a500840`.
- **B-08 — Páginas de error por defecto.** Se agregaron `403.html`, `404.html` y
  `500.html` con la plantilla del sitio y pruebas de renderizado.
  Commit: `4c9bf70`.
- **B-09 — `seed` imprimía contraseñas demo.** Ahora solo lista correos y avisa
  que las claves son de desarrollo. Commit: `73a6767`.
- **B-10 — Ruta temporal fija en pruebas push.** Se reemplazó `/tmp/fake.json`
  por una ruta simbólica, eliminando el aviso B108.
  Commit: `d54930d`.
- **B-11 — `random` en la simulación de pagos.** Se usa `secrets.randbelow`
  (B311). Commit: `22362e0`.
- **B-12 — Falso positivo B406 por `xml.sax.saxutils.escape`.** Se reemplazó por
  `config/exportacion.py::escapar_xml()` basado en `html.escape(..., quote=False)`.
  Commit: `9449b50`.
- **B-13 — Tokens push en los logs.** El aviso de error usa el id del dispositivo,
  nunca el token ni un prefijo. Commit: `1d89e71`.
- **B-14 — Falta `STATIC_ROOT`.** Se configuró `BASE_DIR / "staticfiles"` para
  `collectstatic`. Commit: `4391b2f`.

## 4. Controles que ya existían y se conservaron

- ORM de Django en todas las consultas: no hay SQL construido con texto del
  usuario.
- Autoescape de plantillas activo: no se encontró `|safe` sobre datos de usuario.
- CSRF activo en formularios y vistas `POST`.
- Autorización por rol en vistas y servicios; las descargas de archivos validan
  propietario o administrador.
- Contraseñas con PBKDF2 de Django; nunca se guardan ni se registran en claro.
- Documentos y selfies se cifran con AES-GCM; `uploads/` no se sirve como
  directorio público.
- `.env`, credenciales de Firebase, base SQLite y modelos `.joblib` están en
  `.gitignore`.

## 5. Pendientes y recomendaciones

Ordenados por impacto. No bloquean la entrega, pero deben atenderse antes de un
despliegue real con usuarios.

1. **Caché compartida para los límites.** Los contadores de login, recuperación,
   exportaciones y recomendaciones usan la caché local. Con varios procesos o
   servidores hay que configurar Redis/Memcached; si no, cada proceso lleva su
   propia cuenta.
2. **Verificación de correo (doble opt-in).** Es la forma completa de evitar
   enumeración de cuentas y registros con correos ajenos. El mensaje neutro de
   B-04 reduce la filtración, pero el flujo ideal confirma el correo antes de
   activar la cuenta.
3. **Segundo factor para administradores.** `django-otp` o TOTP para el panel
   `/admin/` y para el panel propio.
4. **CSP y cabeceras en el proxy.** Añadir `Content-Security-Policy` y
   `Permissions-Policy` en Nginx/Caddy. Revisar `SECURE_HSTS_PRELOAD` solo cuando
   todos los subdominios sean HTTPS.
5. **Gestión de claves.** `SECRET_KEY` y `CLAVE_CIFRADO` deben venir de un
   gestor de secretos, no de un `.env` en el servidor. Rotar `CLAVE_CIFRADO`
   requiere re-cifrar los archivos; rotar las claves invalida las firmas de los
   modelos `.joblib` (reentrenar con `python manage.py entrenar_clasificador`).
6. **Pasarela de pagos real.** La suscripción es simulada. Al integrar una
   pasarela, validar la firma de los webhooks, usar idempotency keys y no confiar
   en el monto que envía el cliente.
7. **Servido de archivos en producción.** Confirmar que el servidor web no
   expone `uploads/`; las descargas deben pasar por las vistas que verifican
   permisos. Para volúmenes grandes, evaluar almacenamiento de objetos con URLs
   firmadas de corta duración.
8. **Retención y borrado de datos.** Definir plazos por tipo de dato (documentos,
   selfies, evidencias) y un proceso de anonimización/borrado adicional al de
   `limpiar_archivos_obsoletos`. Respaldos cifrados y con acceso restringido.
9. **Monitoreo y alertas.** Centralizar logs sin datos personales ni tokens,
   alertar por picos de 401/403/429, fallos de pago y errores 500.
10. **Integración continua.** Ejecutar en cada cambio: `manage.py test`,
    `check --deploy`, `bandit` y `pip-audit`. Actualizar dependencias de forma
    programada y volver a fijar versiones.
11. **Proxy inverso.** Si hay un balanceador, definir `TRUST_PROXY_SSL_HEADER` y
    asegurar que `REMOTE_ADDR` sea la IP real (los límites por IP lo usan).
12. **Correo saliente.** Configurar `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
    TLS y un remitente verificado; sin eso los enlaces de recuperación solo se
    imprimen en consola.
13. **Sesiones.** Evaluar `SESSION_EXPIRE_AT_BROWSER_CLOSE` y una duración máxima
    según el riesgo del negocio. Django ya rota la sesión al iniciar sesión.
14. **Documentación de despliegue.** Fijar `DEBUG=False`, `ALLOWED_HOSTS`,
    `collectstatic`, HTTPS y una base de datos con usuario de mínimos permisos.

## 6. Notas de operación

- Las cuentas demo de `seed` siguen existiendo solo con `DEBUG=True`. Al cambiar
  la contraseña de un usuario demo, `seed` ya no la resetea. Las claves demo
  actuales cumplen la política vigente: `Admin1234!`, `Cliente1234!`,
  `Trabajador1234!` y `Aliado1234!`.
- Las contraseñas demo antiguas sin símbolo (`Admin1234`, etc.) siguen sirviendo
  para iniciar sesión en una cuenta ya creada, pero los validadores actuales las
  rechazan si se cambian por formulario.
- Los modelos `.joblib` sin `.sha256` se ignoran por seguridad. Si el motor de
  recomendación usa reglas, es el comportamiento esperado hasta reentrenar.
- Los límites por minuto/hora son ventanas deslizantes simples basadas en caché;
  no son un sistema de cuotas exacto, sino una barrera contra abuso.

## 7. Validación de formularios y pago con tarjeta

### 7.1 Reglas centrales

Las reglas viven en `config/validadores.py` y se usan tanto en los modelos y
formularios como en los servicios. El servidor no confía en el HTML ni en el
JavaScript del navegador: aunque alguien cambie los atributos del formulario,
la petición se vuelve a validar.

| Dato | Regla |
| --- | --- |
| Nombres | 2 a 60 caracteres; letras, tildes, ñ, espacios, apóstrofo y guion |
| Cédula | 6 a 10 dígitos, sin cero inicial |
| Cédula de extranjería / pasaporte | Formato numérico o alfanumérico según el tipo |
| NIT | 9 dígitos + dígito de verificación (algoritmo DIAN) |
| Celular | 10 dígitos empezando por 3 |
| Teléfono fijo | 7 o 10 dígitos |
| Correo | Minúsculas, sin espacios, máximo 254 caracteres |
| Contraseña | 10 a 64 caracteres, mayúscula, minúscula, número y símbolo |
| Dirección | Letras, números y `# - . ,`; máximo 120 caracteres |
| Textos | Sin etiquetas HTML ni caracteres de control; se escapan al mostrar |
| Montos | `Decimal` positivo, 2 decimales y tope de 100.000.000 |
| Calificación | Entero entre 1 y 5 |
| Fechas | Rangos coherentes; vencimiento de tarjeta no pasado |
| Selects | El valor debe pertenecer a la lista definida por el servidor |
| Coordenadas | Latitud -90..90; longitud -180..180; sin NaN/Infinito |

Cada regla tiene pruebas de caso válido, inválido, límites e intentos de
inyección (`<script>`, `' OR 1=1`). Los formularios también incluyen
`maxlength`, `pattern`, `inputmode`, `autocomplete` y JavaScript propio que
bloquea teclas no permitidas y limpia lo pegado. Los campos de cédula y celular
usan `type="text"` con `inputmode="numeric"`.

### 7.2 Formulario de tarjeta 3D

La pantalla `pagos/metodos` permite registrar tarjeta, Nequi o efectivo. Para
tarjetas:

- El número se agrupa 4-4-4-4 (Visa/Mastercard) o 4-6-5 (American Express).
- Se detecta la marca por BIN: Visa 16, Mastercard 16, Amex 15 y otras 13 a 19.
- El algoritmo de Luhn se ejecuta en el navegador y otra vez en el servidor.
- El titular se guarda en mayúsculas, solo letras/tildes/ñ/espacios, máximo 26.
- El vencimiento se escribe `MM/AA` con barra automática y no puede estar vencido.
- El CVV es de 3 dígitos (4 en Amex), se escribe como contraseña y no se muestra
  en la tarjeta 3D.
- Cada campo muestra su error en español; el botón permanece deshabilitado
  hasta que el formulario es válido.
- La tarjeta gira al enfocar el CVV, cambia de color/logo según la marca,
  brilla al completar un campo y se inclina con el puntero. Todo respeta
  `prefers-reduced-motion` y el diseño es responsive.

### 7.3 Datos que se guardan del pago

`MetodoPago` solo almacena:

- tipo de método;
- titular;
- marca (VISA, MASTERCARD, AMEX u OTRA);
- últimos 4 dígitos enmascarados (`•••• 4242`);
- mes y año de vencimiento;
- una referencia simulada de pasarela (`token_pasarela`) que no se deriva del
  número.

Nunca se guardan el número completo ni el CVV. El número y el CVV solo existen
en memoria durante la petición; el formulario borra el CVV de sus datos antes
de devver el control y el número no se vuelve a pintar si hay un error. La vista
usa `@never_cache` para evitar que la página quede en caché y
`@sensitive_post_parameters("numero", "cvv")` para que esos campos no aparezcan
en un informe de error de Django. El registro solo acepta `POST` con CSRF.

### 7.4 Verificación de esta fase

```bash
python manage.py test          # 607 pruebas OK al terminar esa fase (ver total en §8)
python manage.py check         # sin issues
```

Las pruebas de `pagos` cubren Luhn válido e inválido, longitudes por marca,
Amex con CVV de 4, CVV faltante, vencimiento vencido o con formato incorrecto,
titular con números, tipo manipulado, que el número completo y el CVV no se
guarden, que el número no se repinte tras un error, los permisos por rol y las
cabeceras de caché.

## 8. Requisitos nuevos y sus controles

Las 13 historias nuevas (HU-U06 a HU-S24) se implementaron sin cambiar las reglas
de negocio existentes ni la apariencia, salvo el formulario de pago y lo pedido
expresamente. Cada regla se valida dos veces: atributos/JS en el navegador y de
nuevo en el servidor (`config/validadores.py`, modelos y formularios). Los
mensajes de error están en español y aparecen junto al campo.

| Requisito | Control de seguridad |
| --- | --- |
| HU-U06 a HU-U08 | `static/js/validacion.js` muestra errores junto al campo sin desactivar el servidor; la base tiene salto al contenido, foco visible y diseño adaptable. |
| HU-U09 | Foto obligatoria para trabajadores y opcional para los demás; `validar_archivo()` comprueba extensión, MIME, tamaño y píxeles; la vista `usuarios:foto_perfil` solo la entrega al dueño, al administrador o a quien tenga una solicitud en común, con `Cache-Control: private, no-store` y `X-Content-Type-Options: nosniff`. La ruta del archivo nunca viene del navegador. |
| HU-U10 | El asistente es contenido estático revisado; no acepta texto del usuario ni ejecuta HTML. |
| HU-C02 / HU-C14 | La localidad y el barrio salen del catálogo, no de texto libre; el servidor comprueba que el punto marcado esté a 10 km (`ZONA_RADIO_KM`) del barrio elegido. La descripción mínima de 40 caracteres está centralizada en `DESCRIPCION_MINIMA`. |
| HU-C15 / HU-A12 | `PrecioCategoria` guarda mínimos y rangos en la base; el administrador los edita en `/django-admin/`. `MONTO_MIN_SOLICITUD` solo es respaldo si no hay fila activa. El servidor recalcula el mínimo con cada petición. |
| HU-S24 | Leaflet se sirve localmente y los tiles vienen de OpenStreetMap, sin claves. El `403` se originaba en `SECURE_REFERRER_POLICY = "same-origin"`: el navegador no enviaba `Referer` al servidor de tiles y OSM lo exige. Se cambió a `strict-origin-when-cross-origin` (solo el origen, sin ruta ni datos). Si falla un tile (`tileerror`) o la librería, se muestra un aviso y se puede usar la ubicación aproximada del barrio; el servidor valida esa coordenada igual que la marcada a mano. |
| HU-C16 / HU-T20 | Las respuestas rápidas son frases fijas por rol que solo llenan el campo; el trabajador nunca ve las del cliente y viceversa. El texto final se envía por el mismo `enviar_mensaje()`, que aplica `limpiar_texto(maximo=2000)` y rechaza HTML. |
| HU-C17 / HU-T21 | Los PDF usan ReportLab y `escapar_xml()` para todo texto del usuario; los filtros de estado y fecha se validan antes de consultar; hay `rol_requerido` por historial, límite `EXPORTACIONES_POR_MINUTO`, tope `MAX_FILAS_EXPORTACION` y `Cache-Control: private, no-store`. |

El inventario quedó en 86 historias activas: 75 originales + 13 nuevas - `HU-C03`
(absorbida por HU-C14) - `HU-T14` (absorbida por HU-T21). No existe el rol
"Postulante": solo `Solicitud.trabajador`.

### Verificación final

```bash
python manage.py test                    # 673 pruebas OK
python manage.py check                   # sin issues
python manage.py check --deploy          # solo advertencias de entorno esperadas
python manage.py makemigrations --check --dry-run   # sin cambios pendientes
bandit -q -r anuncios config mensajeria pagos panel_admin recomendacion seguridad solicitudes tareas usuarios
                                         # sin hallazgos Medium/High (`-r .` incluye el .venv y da falsos positivos)
pip-audit --local                        # sin vulnerabilidades
pip-audit -r requirements.txt            # sin vulnerabilidades
```

Las pruebas nuevas cubren, entre otros: error visible por campo y longitud
mínima de 40, precio por categoría leído de la base, punto lejano rechazado,
aviso del mapa en el HTML, respuestas rápidas separadas por rol, descarga PDF
por dueño, filtros conservados en el enlace y límite de descargas seguidas.

## 9. Bloques 1 a 6 (auditoría final)

| Bloque | Commit | Cambio principal |
| --- | --- | --- |
| 1 | `bf8d937` | Referrer policy para OSM, confirmación de contraseña y errores visibles en registro. |
| 2 | `e8d5cce` | Diseño mobile-first desde 320 px, progreso y estados de carga/vacío/error. |
| 3 | `0e2ec0d` | Contador y ejemplos de descripción, sugerencias por barrio/localidad, marcador en tiempo real y validación de zona en cliente. |
| 4 | `02cfaed` | Foto de perfil solo JPG/PNG/WebP (5 MB) con vista previa y recorte; fortaleza Mala/Débil/Segura/Excelente con requisitos pendientes. |
| 5 | `43170d8` | Respuestas rápidas con las cuatro frases pedidas y FAQ con recuperación de contraseña y qué hacer si algo falla. |
| 6 | (este bloque) | Logo vectorial en el PDF del historial, correo del titular y comprobación del rango de fechas en el documento. |

Decisiones documentadas: no hay API de geocodificación gratuita configurada, así
que la dirección sugerida se deriva de las coordenadas del barrio del catálogo;
el radio de zona es `ZONA_RADIO_KM = 10`, igual en cliente y servidor; el logo
del PDF se dibuja con ReportLab (sin archivos ni servicios externos); las
respuestas rápidas se reparten por rol para que cada frase sea coherente con
quien la escribe; y no se añadieron dependencias ni variables de entorno.
