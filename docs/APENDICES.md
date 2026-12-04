# Apéndices del proyecto Cambell

> **Nota de transparencia:** Este documento fue redactado como parte de la auditoría solicitada para cumplir los ítems 1 a 4 de la lista de chequeo de evaluación. El contenido se elaboró con base en el estado real del proyecto Cambell (aplicación Django para servicios a domicilio), pero el documento como tal no existía previamente en el repositorio.

---

## Apéndice 1. Negociación y su importancia en proyectos de software

### 1.1 Concepto de negociación

La **negociación** es un proceso de comunicación entre dos o más partes que tienen intereses, necesidades u objetivos que pueden ser comunes, diferentes o incluso opuestos, y que buscan llegar a un acuerdo aceptable para todas. No se trata simplemente de “ganar” o “ceder”, sino de construir una solución mediante el intercambio de información, propuestas, concesiones y compromisos.

En términos prácticos, negociar implica:

- **Identificar intereses:** comprender qué necesita realmente cada parte, más allá de la posición inicial que expresa.
- **Proponer alternativas:** presentar opciones que permitan acercar posiciones.
- **Evaluar concesiones:** decidir qué se puede ceder, qué no es negociable y bajo qué condiciones.
- **Llegar a un acuerdo:** formalizar compromisos claros, con responsabilidades, plazos, costos y criterios de aceptación.

En el contexto de proyectos de software, la negociación ocurre entre actores como el cliente, el equipo de desarrollo, el administrador del proyecto, proveedores tecnológicos, aliados comerciales y usuarios finales. Cada actor aporta expectativas distintas: el cliente puede priorizar costo y plazo; el equipo técnico, la viabilidad y la calidad; y los usuarios, la facilidad de uso y la seguridad.

### 1.2 Importancia de la negociación en proyectos de software

La negociación es fundamental en proyectos de software porque el desarrollo de un sistema involucra recursos limitados, incertidumbre técnica, cambios en los requisitos y múltiples interesados. Una negociación adecuada permite tomar decisiones equilibradas y evitar conflictos que afecten el resultado del proyecto.

#### 1.2.1 Alineación de expectativas

Los clientes y usuarios suelen tener ideas distintas sobre lo que el software debe hacer. La negociación permite aclarar el alcance, definir prioridades y acordar qué funcionalidades se entregarán en cada fase. En Cambell, por ejemplo, fue necesario negociar el alcance de módulos como registro por roles, verificación de trabajadores, pagos, mensajería, reportes y recomendaciones, para evitar promesas que no pudieran cumplirse dentro del tiempo disponible.

#### 1.2.2 Gestión del alcance, tiempo y costo

Todo proyecto de software se ve afectado por la restricción clásica de alcance, tiempo y costo. Si se agrega una nueva funcionalidad, puede aumentar el tiempo de desarrollo o el presupuesto. Negociar permite decidir si una característica entra en el sprint actual, se pospone o se reemplaza por una alternativa más viable. Esto evita el crecimiento descontrolado del alcance (*scope creep*).

#### 1.2.3 Prevención y resolución de conflictos

Los conflictos son normales en proyectos de software: desacuerdos sobre prioridades, retrasos, errores, cambios de requisitos o diferencias técnicas. La negociación proporciona un mecanismo para abordar estos conflictos de forma estructurada, buscando acuerdos en lugar de imponer decisiones. Una mala negociación puede generar retrabajo, retrasos, sobrecostos o insatisfacción del cliente.

#### 1.2.4 Mejora de la calidad del producto

Cuando el equipo negocia adecuadamente los criterios de aceptación, las pruebas, los tiempos de revisión y los estándares de seguridad, el producto final mejora. En Cambell, negociar reglas de validación, manejo de excepciones, protección de datos y flujos de verificación contribuye a que el sistema sea más confiable y seguro.

#### 1.2.5 Fortalecimiento de la relación entre las partes

Una negociación transparente genera confianza. El cliente comprende las limitaciones técnicas y el equipo entiende las necesidades del negocio. Esta relación facilita futuras iteraciones, mantenimiento y evolución del software.

### 1.3 Conclusión del apéndice

La negociación en proyectos de software no es un evento aislado, sino un proceso continuo que acompaña la definición de requisitos, la planificación, el desarrollo, las pruebas y la entrega. Su importancia radica en que permite equilibrar necesidades, recursos y restricciones, logrando acuerdos que hagan viable, útil y sostenible el producto de software.

---

## Apéndice 2. Actitud estratégica y propositiva en la mesa de negociación

### 2.1 Actitud estratégica y propositiva

Una **actitud estratégica** en la negociación significa preparar la conversación con objetivos claros, conocer los intereses propios y los de la otra parte, anticipar riesgos y definir alternativas antes de llegar a la mesa. No se improvisa: se planifica qué se quiere lograr, qué se puede conceder y cuáles son los límites.

Una **actitud propositiva** significa no quedarse en el problema, sino presentar propuestas concretas para resolverlo. En lugar de responder con rechazo ante un conflicto, la parte propositiva plantea opciones, criterios y caminos de solución.

En un proyecto de software, esta actitud se demuestra cuando el equipo:

- Escucha el requerimiento del cliente y lo traduce en una propuesta técnica viable.
- Identifica riesgos antes de que se conviertan en fallas.
- Propone alternativas cuando una solicitud no es posible en el tiempo o presupuesto acordado.
- Busca acuerdos que protejan la calidad del sistema sin ignorar las necesidades del negocio.

### 2.2 Orientación a la solución de conflictos

Los conflictos en proyectos de software pueden surgir por cambios de alcance, retrasos, diferencias en prioridades, errores en la implementación o expectativas no cumplidas. La orientación a la solución de conflictos consiste en abordar el desacuerdo con enfoque constructivo, buscando el interés común: entregar un software funcional, seguro y útil.

#### Estrategias aplicadas

| Situación de conflicto | Estrategia estratégica | Propuesta de solución |
|---|---|---|
| El cliente pide una funcionalidad nueva en medio del sprint | Evaluar impacto en alcance, tiempo y costo | Registrar el cambio, estimarlo y decidir si entra en el sprint actual o se mueve al siguiente |
| Hay desacuerdo sobre el diseño de una pantalla | Centrar la discusión en el usuario y el objetivo | Presentar prototipo, validar criterios de usabilidad y acordar ajustes mínimos |
| Un módulo presenta errores antes de la entrega | Priorizar estabilidad sobre nuevas funciones | Corregir defectos críticos, ejecutar pruebas y comunicar el nuevo estado con transparencia |
| El presupuesto no alcanza para todas las funciones | Separar lo esencial de lo deseable | Negociar un MVP con funcionalidades prioritarias y dejar mejoras para fases posteriores |

### 2.3 Técnicas de comunicación asertiva

La **comunicación asertiva** es la capacidad de expresar ideas, necesidades, acuerdos o desacuerdos de forma clara, respetuosa y firme, sin agresividad y sin pasividad. En una mesa de negociación de software, la asertividad evita malentendidos y permite defender criterios técnicos sin dañar la relación.

#### Técnicas asertivas aplicables

1. **Mensajes claros y específicos:** en lugar de decir “eso está difícil”, se dice “esa funcionalidad requiere 3 días adicionales de desarrollo y pruebas, por lo que afectaría la fecha de entrega del sprint”.
2. **Uso de hechos y evidencias:** sustentar la posición con datos, pruebas, errores encontrados, métricas o criterios de aceptación. Por ejemplo: “La validación actual rechaza archivos inválidos y el formulario muestra el error al usuario”.
3. **Escucha activa:** escuchar la preocupación del cliente, parafrasearla y confirmar comprensión antes de responder. Ejemplo: “Entiendo que le preocupa el tiempo de entrega; propongo priorizar el CRUD y dejar el reporte avanzado para el siguiente sprint”.
4. **Separar a la persona del problema:** criticar el problema, no a la persona. Se habla de “el requisito”, “el riesgo” o “el impacto”, no de culpables.
5. **Establecer límites con respeto:** decir “no” cuando algo no es viable, pero ofreciendo una alternativa. Ejemplo: “No es viable entregar el módulo completo en dos días sin pruebas, pero sí podemos entregar la versión funcional básica con validaciones y dejar la exportación para la siguiente iteración”.

### 2.4 Técnicas de comunicación persuasiva

La **comunicación persuasiva** busca convencer a la otra parte con argumentos razonables, evidencia y propuestas de valor. No se basa en imponer, sino en mostrar por qué una alternativa es conveniente para el proyecto.

#### Técnicas persuasivas aplicables

1. **Argumentación basada en beneficio:** explicar cómo la decisión beneficia al cliente o al usuario. Ejemplo: “Validar los datos de entrada reduce errores en producción y evita que los usuarios pierdan tiempo por registros incorrectos”.
2. **Prueba social o técnica:** usar buenas prácticas, estándares o experiencias previas. Ejemplo: “Organizar el proyecto por módulos y servicios facilita el mantenimiento y reduce el riesgo de errores al hacer cambios”.
3. **Propuesta de alternativas:** en vez de cerrar la conversación, presentar opciones A, B y C con costos y beneficios. Esto da control a la otra parte y facilita el acuerdo.
4. **Enfoque en el objetivo común:** recordar que todas las partes buscan el mismo resultado: un software funcional, seguro y entregado a tiempo.
5. **Cierre con acuerdo verificable:** terminar la negociación con compromisos concretos: qué se hará, quién lo hará, cuándo se entregará y cómo se validará.

### 2.5 Aplicación a la mesa de negociación de Cambell

En el proyecto Cambell, una mesa de negociación estratégica y propositiva puede desarrollarse así:

- **Preparación:** el equipo revisa el estado del sistema, identifica módulos completos, pendientes y riesgos técnicos.
- **Apertura:** se presenta el objetivo de la reunión y la agenda: alcance, presupuesto, cronograma y riesgos.
- **Exploración:** el cliente expone prioridades; el equipo escucha y pregunta para entender el interés real.
- **Propuesta:** el equipo presenta alternativas técnicas, estimaciones y consecuencias de cada decisión.
- **Acuerdo:** se define qué se entrega, en qué plazo, con qué costo y con qué criterios de aceptación.
- **Cierre:** se documenta el acuerdo y se establecen responsables y fechas de seguimiento.

### 2.6 Conclusión del apéndice

La actitud estratégica y propositiva, apoyada en comunicación asertiva y persuasiva, permite que la mesa de negociación no sea un espacio de confrontación, sino un mecanismo para tomar decisiones informadas. En proyectos de software, esta combinación ayuda a resolver conflictos, proteger la viabilidad del producto y mantener una relación profesional entre las partes.

---

## Apéndice 3. Presupuesto de elaboración y marco de negociación tecnológica

### 3.1 Objetivo del presupuesto

El presupuesto de elaboración define los costos estimados necesarios para planear, diseñar, desarrollar, probar, desplegar y documentar el software Cambell. Su propósito es asegurar la **viabilidad económica** del proyecto, permitiendo que las decisiones técnicas y funcionales se tomen dentro de un margen realista de recursos.

Este presupuesto se presenta como una estimación académica y de planificación para el proyecto, coherente con el alcance actual del repositorio. No reemplaza una cotización comercial formal; sirve como base para la negociación y el control del proyecto.

### 3.2 Alcance económico considerado

El presupuesto cubre:

- Análisis y levantamiento de requisitos.
- Diseño de interfaz y experiencia de usuario.
- Desarrollo backend en Python/Django.
- Desarrollo frontend con templates HTML, CSS y JavaScript.
- Implementación de base de datos, validaciones y manejo de errores.
- Pruebas funcionales y correcciones.
- Documentación técnica y apéndices de negociación.
- Despliegue local/demostración y soporte inicial.

No cubre: campañas de marketing, hosting productivo a gran escala, adquisición de hardware para usuarios finales, ni mantenimiento evolutivo posterior a la entrega académica.

### 3.3 Presupuesto detallado

| Categoría | Descripción | Cantidad | Valor unitario (COP) | Subtotal (COP) |
|---|---|---:|---:|---:|
| Análisis y requisitos | Levantamiento, historias de usuario, reglas de negocio y alcance | 40 h | $35.000 | $1.400.000 |
| Diseño UI/UX | Wireframes, diseño visual, modo oscuro/claro, responsive | 48 h | $35.000 | $1.680.000 |
| Desarrollo backend | Django, modelos, vistas, servicios, validaciones, permisos | 120 h | $40.000 | $4.800.000 |
| Desarrollo frontend | Templates, CSS, JS, accesibilidad básica, componentes | 72 h | $35.000 | $2.520.000 |
| Base de datos y datos de prueba | Modelado, migraciones, seed, ajustes SQLite/MySQL | 24 h | $35.000 | $840.000 |
| Pruebas y QA | Pruebas unitarias, funcionales, correcciones y regresión | 48 h | $32.000 | $1.536.000 |
| Seguridad y validación | Validación de entrada, control de acceso, manejo de excepciones, archivos | 24 h | $38.000 | $912.000 |
| Documentación | README, manual técnico, apéndices y evidencias | 24 h | $30.000 | $720.000 |
| Gestión de proyecto | Coordinación, seguimiento, reuniones y control de cambios | 24 h | $35.000 | $840.000 |
| Infraestructura de desarrollo | Herramientas, entorno, pruebas locales, servicios de apoyo | 1 | $600.000 | $600.000 |
| Contingencia | Reserva del 10% para imprevistos técnicos | 1 | $1.584.800 | $1.584.800 |
| **Total estimado** | | | | **$17.432.800** |

### 3.4 Cronograma de sprints

El cronograma se organiza en sprints de 2 semanas. El presupuesto y el alcance están alineados con estos sprints: cada sprint tiene entregables verificables y un costo asociado.

| Sprint | Duración | Objetivo | Entregables principales | Costo estimado (COP) |
|---|---|---|---|---:|
| Sprint 1 | Semana 1-2 | Análisis y base del proyecto | Requisitos, roles, estructura Django, configuración, modelo inicial | $1.900.000 |
| Sprint 2 | Semana 3-4 | Autenticación y usuarios | Registro, login, perfiles, validaciones, recuperación de cuenta | $2.200.000 |
| Sprint 3 | Semana 5-6 | Solicitudes y flujo principal | CRUD/flujo de solicitudes, estados, asignación, historial | $2.450.000 |
| Sprint 4 | Semana 7-8 | Pagos, mensajería y seguridad | Métodos de pago, comprobantes, chat/notificaciones, controles de seguridad | $2.650.000 |
| Sprint 5 | Semana 9-10 | Panel admin y reportes | Gestión de usuarios/verificaciones, estadísticas, filtros, exportaciones | $2.350.000 |
| Sprint 6 | Semana 11-12 | Pruebas, ajustes y documentación | Correcciones, pruebas, documentación, apéndices y presentación | $2.298.000 |
| Contingencia | Transversal | Riesgos e imprevistos | Reserva para cambios menores o correcciones técnicas | $1.584.800 |
| **Total** | 12 semanas | | | **$17.432.800** |

### 3.5 Alineación del presupuesto con el cronograma

La viabilidad económica se asegura porque:

- **Cada sprint tiene alcance definido:** se evita invertir horas en funcionalidades no priorizadas.
- **Los costos se distribuyen por entregables:** permite controlar desviaciones por fase.
- **Existe reserva de contingencia:** el 10% cubre imprevistos sin comprometer la entrega del núcleo funcional.
- **La priorización es incremental:** primero se asegura la base técnica y los flujos críticos, luego reportes, ajustes y documentación.
- **El presupuesto es coherente con el alcance real:** Cambell ya contiene módulos de usuarios, solicitudes, pagos, mensajería, seguridad, anuncios, panel administrativo y recomendaciones, lo cual justifica la distribución por sprints.

### 3.6 Marco de negociación tecnológica

El **marco de negociación tecnológica** establece los criterios para decidir tecnologías, servicios, costos y condiciones de entrega. Su objetivo es que la decisión técnica no solo sea posible, sino también económica y operativa.

#### Criterios de negociación

1. **Costo total:** licencias, infraestructura, desarrollo, mantenimiento y capacitación.
2. **Compatibilidad:** la tecnología debe integrarse con el stack actual del proyecto.
3. **Seguridad:** debe permitir validación, control de acceso, manejo seguro de datos y trazabilidad.
4. **Escalabilidad:** debe soportar crecimiento futuro sin rehacer el sistema completo.
5. **Soporte y comunidad:** se priorizan tecnologías con documentación y soporte activo.
6. **Tiempo de implementación:** la tecnología debe ser viable dentro del cronograma de sprints.

#### Acuerdos de negociación propuestos

- Priorizar herramientas de código abierto o sin costo de licencia en la fase académica.
- Mantener Django como base backend por estabilidad, rapidez de desarrollo y ecosistema.
- Usar SQLite para desarrollo/pruebas y dejar MySQL/MariaDB como opción configurable para despliegue.
- Aceptar cambios de alcance solo mediante evaluación de impacto en costo, tiempo y riesgo.
- Definir entregas por sprint con criterios de aceptación y evidencia de pruebas.

### 3.7 Conclusión del apéndice

El presupuesto y el cronograma de sprints muestran que el proyecto Cambell es económicamente viable en su alcance definido. La negociación tecnológica permite controlar costos, seleccionar herramientas adecuadas y tomar decisiones justificadas, evitando comprometer la calidad del software o la fecha de entrega.

---

## Apéndice 4. Negociación tecnológica y su relación con el SDLC

### 4.1 Definición de negociación tecnológica (NT)

La **Negociación Tecnológica (NT)** es el proceso mediante el cual las partes interesadas en un proyecto evalúan, comparan, seleccionan y acuerdan las tecnologías, herramientas, servicios y condiciones técnicas necesarias para construir una solución de software. Esta negociación no se limita al precio: también considera compatibilidad, seguridad, rendimiento, soporte, escalabilidad, riesgos, tiempos de implementación y costos de mantenimiento.

En una NT se busca responder preguntas como:

- ¿Qué tecnología se va a usar y por qué?
- ¿Qué alcance técnico tendrá la solución?
- ¿Qué costos y riesgos implica la decisión?
- ¿Qué alternativas existen si la tecnología elegida no cumple?
- ¿Cómo se garantizará que la tecnología apoye los objetivos del negocio?

### 4.2 Relación de la NT con el ciclo de vida del software (SDLC)

El **SDLC** (*Software Development Life Cycle* o ciclo de vida del desarrollo de software) es el conjunto de fases que guían la planificación, construcción, prueba, despliegue y mantenimiento de un sistema. La negociación tecnológica se relaciona con todas las fases, porque las decisiones técnicas tomadas al inicio afectan el desarrollo, las pruebas, la operación y la evolución del sistema.

| Fase del SDLC | Relación con la negociación tecnológica | Aplicación en Cambell |
|---|---|---|
| **1. Análisis de requisitos** | Se negocia qué necesidades del negocio se pueden cubrir con tecnología disponible y dentro del presupuesto. | Definir roles, flujos de solicitud, pagos, mensajería y verificación según viabilidad técnica. |
| **2. Diseño** | Se acuerdan arquitectura, base de datos, interfaces, seguridad y componentes. | Seleccionar Django, estructura por apps, templates, validadores y modelo de datos. |
| **3. Implementación** | Se negocian herramientas, librerías, estándares de código y prioridades de desarrollo. | Uso de Python/Django, Pillow, openpyxl, reportlab, cryptography y validaciones propias. |
| **4. Pruebas** | Se acuerdan criterios de calidad, pruebas automatizadas, manejo de errores y aceptación. | Ejecución de `manage.py check`, pruebas unitarias y validación de flujos CRUD/reportes. |
| **5. Despliegue** | Se negocia entorno de ejecución, configuración, variables de entorno y costos de infraestructura. | Configuración por `.env`, ejecución local, opción SQLite/MySQL y archivos estáticos/media. |
| **6. Mantenimiento** | Se acuerdan soporte, corrección de errores, mejoras y escalabilidad futura. | Backlog de mejoras, corrección de defectos, actualización de dependencias y monitoreo. |

### 4.3 Tipo de tecnología involucrada

La negociación tecnológica de Cambell involucra tres tipos de tecnología:

#### 4.3.1 Software

| Componente | Tecnología | Rol en la solución |
|---|---|---|
| Lenguaje | Python 3 | Implementación de la lógica del sistema |
| Framework backend | Django 6 | Estructura MVC/MTV, ORM, autenticación, administración, rutas y seguridad |
| Base de datos | SQLite (desarrollo) / MySQL-MariaDB (opción) | Persistencia de usuarios, solicitudes, pagos, mensajes y reportes |
| Frontend | HTML, CSS, JavaScript | Interfaz de usuario, validaciones visuales, interacción y responsive |
| Librerías | Pillow, openpyxl, reportlab, cryptography, scikit-learn, joblib, firebase-admin | Imágenes, reportes, cifrado, recomendación y notificaciones |
| Control de versiones | Git | Trazabilidad de cambios y trabajo colaborativo |

#### 4.3.2 Hardware

| Componente | Uso | Justificación |
|---|---|---|
| Computador de desarrollo | Programación, pruebas y ejecución local | Recurso mínimo para construir y validar el sistema |
| Dispositivo móvil o navegador de escritorio | Pruebas responsive y de usabilidad | Verificar la experiencia del usuario en distintos tamaños de pantalla |
| Servidor/local o nube (futuro) | Despliegue del sistema | Necesario para que usuarios reales accedan a la aplicación |

#### 4.3.3 Servicios

| Servicio | Uso | Observación |
|---|---|---|
| Servicio de base de datos | Almacenamiento y consulta de información | SQLite en desarrollo; MySQL/MariaDB configurable |
| Servicio de archivos/media | Carga y consulta controlada de imágenes/documentos | Se gestionan rutas y validaciones de archivos |
| Servicio de notificaciones push (opcional) | Envío de notificaciones FCM | Depende de configuración y credenciales |
| Servicio de correo (configurable) | Recuperación de contraseña/comunicaciones | Configurable por entorno |
| Servicio de despliegue/hosting (futuro) | Publicación del sistema | Se negocia según costo, disponibilidad y seguridad |

### 4.4 Alcance técnico claro y sin ambigüedades

El alcance técnico acordado para Cambell es el siguiente:

#### Incluye

- Aplicación web desarrollada en Python/Django.
- Gestión de usuarios con roles: cliente, trabajador, administrador y aliado comercial.
- Registro, autenticación, perfil y control de acceso por rol.
- Gestión de solicitudes de servicio: creación, consulta, aceptación/rechazo/cancelación/finalización según flujo definido.
- Gestión de pagos, métodos de pago, comprobantes e ingresos.
- Mensajería/notificaciones internas y módulos de seguridad.
- Panel administrativo con consultas, filtros y exportación de reportes.
- Validación de datos de entrada y manejo de errores mediante excepciones y validadores.
- Estructura organizada por aplicaciones Django, templates, archivos estáticos y servicios.

#### No incluye

- Aplicación móvil nativa Android/iOS.
- Integración real con pasarela de pagos productiva en esta entrega académica, salvo simulación o configuración prevista.
- Infraestructura de producción de alta disponibilidad.
- Integraciones externas no configuradas en el entorno actual.
- Soporte 24/7 o mantenimiento contractual posterior a la entrega.

#### Criterios de aceptación técnica

- El proyecto debe iniciar sin errores con las instrucciones documentadas.
- Los módulos principales deben permitir operaciones CRUD o flujos equivalentes según el requerimiento.
- Los formularios deben validar datos inválidos y mostrar mensajes claros.
- El sistema debe manejar errores esperados sin caerse.
- Deben existir reportes o consultas con filtros/ordenamiento/búsqueda/exportación según el módulo.

### 4.5 Propuesta de negociación tecnológica

Se propone la siguiente negociación tecnológica para Cambell:

#### Propuesta A: Mantener stack actual (recomendada)

- **Tecnología:** Python + Django + SQLite/MySQL opcional + HTML/CSS/JS.
- **Ventaja:** aprovecha el código ya construido, reduce riesgo, acelera entrega y facilita pruebas.
- **Costo:** bajo en licencias; principalmente horas de desarrollo y QA.
- **Riesgo:** escalabilidad limitada si no se planifica despliegue productivo.
- **Decisión:** aceptar para la entrega académica y operación inicial.

#### Propuesta B: Migrar a arquitectura separada frontend/backend

- **Tecnología:** Django REST + frontend SPA (React/Vue).
- **Ventaja:** mayor separación de responsabilidades y escalabilidad frontend.
- **Costo:** alto; requiere rediseño, nuevos endpoints, autenticación API y más pruebas.
- **Riesgo:** incumplimiento del cronograma actual.
- **Decisión:** no aceptar en la fase actual; dejar como evolución futura.

#### Propuesta C: Contratar servicios externos completos

- **Tecnología:** BaaS/pasarela/notificaciones/hosting administrado desde el inicio.
- **Ventaja:** reduce desarrollo de infraestructura.
- **Costo:** recurrente y dependiente de proveedores.
- **Riesgo:** dependencia externa y mayor complejidad de configuración.
- **Decisión:** aceptar solo servicios puntuales y opcionales, manteniendo el núcleo en Django.

### 4.6 Acuerdo de negociación tecnológica sugerido

Las partes acuerdan:

1. Mantener el stack Python/Django por viabilidad técnica, económica y temporal.
2. Conservar la estructura modular del proyecto para facilitar mantenimiento.
3. Priorizar seguridad, validación y manejo de errores antes de agregar nuevas funcionalidades.
4. Evaluar cualquier cambio tecnológico con una matriz de impacto: costo, tiempo, riesgo y beneficio.
5. Documentar toda decisión técnica y su justificación dentro del SDLC.

### 4.7 Conclusión del apéndice

La negociación tecnológica es un componente clave del SDLC porque garantiza que las decisiones técnicas no se tomen de forma aislada, sino considerando alcance, costo, riesgo, calidad y objetivos del negocio. En Cambell, la NT permite justificar el uso de Django y las tecnologías asociadas, definir un alcance técnico claro y establecer una propuesta viable para el desarrollo y la evaluación del proyecto.