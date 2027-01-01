# Matriz de requisitos — Directiva Conjunta 007 de 2025

Cada requisito tiene un ID estable (`D007-ARTn`) que se usa en pruebas, mensajes de error y documentación.

**Fuente:** texto completo de la directiva en [`fuentes/directiva-conjunta-007-2025.pdf`](fuentes/directiva-conjunta-007-2025.pdf) (texto extraído en [`.txt`](fuentes/directiva-conjunta-007-2025.txt)). Los artículos 6 y 13 se transcriben también en [`fuentes/`](fuentes/) y se verificó que coinciden palabra por palabra con el PDF.

> **Aviso:** esta matriz la elaboró un desarrollador, no un abogado. Antes de dar la matriz por revisada (criterio de cierre del paso 0.2) debe revisarla una persona con formación jurídica. La directiva entró en vigor a su promulgación (30 de septiembre de 2025) y los sujetos obligados tienen **6 meses** para cumplirla (art. 30).

## Matriz principal

| ID | Art. | Qué exige la directiva | Qué hace la herramienta | Módulo / comando | Fase | Estado |
|---|---|---|---|---|---|---|
| `D007-ART6` | 6 | Aplica si se cumple **al menos uno** de 3 criterios (IA, SDA, rastreo de individuos) | 3 preguntas, una por criterio | `clasificador.py`, `tk classify` | 2 | Implementado |
| `D007-ART6-C1` | 6.1 | Utiliza inteligencia artificial (definición: art. 2 g) | Pregunta con la definición | `clasificador.py` | 2 | Implementado |
| `D007-ART6-C2` | 6.2 | Es un SDA (definición y **exclusiones**: art. 2 f) | Pregunta con la definición y las exclusiones | `clasificador.py` | 2 | Implementado |
| `D007-ART6-C3` | 6.3 | Recolecta datos de individuos (geolocalización y otros sensibles) para rastreo por proximidad y monitoreo de riesgos | Pregunta | `clasificador.py` | 2 | Implementado |
| `D007-ART9` | 9 | Contenido mínimo a publicar (literales a–i y parágrafo) | Modelo de la ficha; ver tabla siguiente | `ficha.py`, `tk init`, `tk validate` | 1 | Implementado |
| `D007-ART10` | 10 | Sistema suspendido o descontinuado: informar **una vez, en máximo 3 meses**, el motivo y la fecha de la decisión | Campos `motivo_estado` y `fecha_decision_estado`, obligatorios en esos estados. **No** se verifica el plazo de 3 meses | `ficha.py` | 1 | Parcial |
| `D007-ART11` | 11 | Sistema construido con **código reutilizado**: informar sistema(s) de origen, funcionalidades heredadas y razones | Declaración obligatoria `usa_codigo_reutilizado` (sí/no). Si es «sí», `codigo_reutilizado` exige al menos un sistema con `sistema_origen`, `funcionalidades` y `razones`; si es «no», no puede haber detalle. La página pública lo muestra solo si hay código reutilizado | `ficha.py`, `tk init`, `tk validate`, `tk publish` | 1 / 3 | Implementado |
| `D007-ART12` | 12 | Canal de contacto para objeciones y revisiones (Res. 1519 de 2020 MinTIC): indicar el área o funcionario responsable, el plazo de presentación y el plazo de respuesta de fondo | Campos obligatorios `contacto_objeciones`, `area_responsable_objeciones`, `plazo_objeciones` y `plazo_respuesta_objeciones`, todos publicados en la página. SDK: rutas `/objeciones` (presentar, consultar, revisar, responder) con revisor humano identificado, estados y plazo en días hábiles | `ficha.py`; `sdk/objeciones.py`, `sdk/web.py` | 1 / 5.3 | Implementado (ver «Decisiones de diseño del SDK») |
| `D007-ART13` | 13 | Mayor exigencia: 7 finalidades que obligan a publicar información adicional (a–f) | Ver tablas siguientes | `clasificador.py`, `exigencias.py` | 2 | Implementado |
| `D007-ART14` | 14 | Para los sistemas del art. 13: **análisis de impacto algorítmico previo** al despliegue, documentado y publicado. Las auditorías posteriores son opcionales («podrán») | `tk impact init` crea `impact-assessment.md` (6 secciones); `tk validate` detecta las vacías; el «Resumen publicable» se publica. Las auditorías posteriores no se modelan | `impacto.py`, `tk impact init` | 3.2 | Implementado (sin auditorías posteriores) |
| `D007-ART9-PUB` | 9 (encabezado y parágrafo), 5 d) y e), 13 par. 1 | **Publicar** la información en el sitio web oficial, en lenguaje claro, accesible y comprensible, y mantenerla actualizada | `tk publish` genera `index.html` (página en lenguaje claro y accesible) y `ficha.json` (datos abiertos) + `ficha.schema.json`. La entidad debe subirlos a su sitio | `publicacion.py`, `tk publish` | 3.1 | Implementado; ver pendientes |
| `D007-ART15` | 15 | Chatbots/asistentes con RPA o IA: informar **antes de iniciar la interacción**, de forma clara, visible y en lenguaje comprensible, que es un sistema automatizado y lo que implica | `AvisoChatbot`/`@con_aviso` antepone el aviso a la primera respuesta de cada conversación; `GET /aviso` da el texto para mostrarlo al abrir el chat | `sdk/aviso.py`, `sdk/web.py` | 5.1 | Implementado; el texto por defecto **no viene de la directiva** y requiere revisión jurídica |
| `D007-ART20` | 20 | **Reporte anual**: encuesta del Ministerio Público (5 de sept. – 5 de feb.) sobre los parámetros de los arts. 9 y 13 | Posible exportación de la ficha para diligenciarla | — | `[Propuesto]` | No implementado |
| `D007-ART22` | 22 | Actualizar sin dilación ante modificaciones significativas: **objetivos, criterios de decisión, tipo de datos, proveedores, metodologías de entrenamiento, análisis de impacto o medidas de mitigación** | `tk changelog add/list` registra en `changelog.yaml` los 7 tipos de cambio del art. 22 y actualiza versión y fecha de la ficha; `tk validate` avisa si la ficha lleva más de 12 meses sin actualizar (con `--estricto` falla) y la acción de GitHub lo muestra como anotación | `changelog.py`, `tk changelog`, `tk validate` | 4.2 | Implementado (el historial no se publica en la página) |
| `D007-ART23` | 23 | Contratos con proveedores deben incluir cláusulas para que entreguen la información exigida y adopten buenas prácticas | Cláusulas tipo | — | Post-1.0 | Pendiente |

## Art. 9: contenido mínimo (la ficha)

Implementado en `ficha.py`. Todos los campos aplican a todo sistema cubierto.

| Literal | Qué pide la directiva | Campo(s) de la ficha |
|---|---|---|
| a) | Nombre del sistema | `nombre` |
| b) | Objetivo | `objetivo` |
| c) | Función institucional (trámite o proceso en que interviene y su rol) | `funcion` |
| d) | Estado: **desarrollo, implementación, suspensión o descontinuación**. En desarrollo, fecha estimada de paso a implementación | `estado` (`desarrollo`, `implementacion`, `suspension`, `descontinuacion`); `fecha_estimada_implementacion` (obligatoria en desarrollo) |
| e) | Declaración expresa sobre si usa datos personales | `usa_datos_personales` |
| f) | Tipo de datos utilizados (texto, imágenes, sonidos, documentos, registros transaccionales, biométricos, localización, personales, censales...) | `tipos_de_datos` (obligatorio **siempre**, haya o no datos personales) |
| g) | Desarrollador: si fue interno o, si no, la entidad(es) o empresa(s) responsables | `desarrollador` |
| h) | Contacto para objeciones: correo y/o medio institucional, **más el plazo** de presentación (art. 12) | `contacto_objeciones`, `plazo_objeciones` |
| i) | Contacto para más información: medio de contacto (consultas se resuelven según el art. 14 de la Ley 1755) | `contacto_informacion` |
| Parágrafo | Actualizar **cada año**; lenguaje claro y accesible | `fecha_actualizacion` (alerta a los 12 meses: paso 4.2); lenguaje claro y accesible: `tk publish` (ver «Publicación») |

Decisiones de diseño que **no** vienen de la directiva:

| Decisión | Motivo |
|---|---|
| `version` con formato `MAYOR.MENOR.PARCHE` | Control de cambios de la ficha |
| `fecha_actualizacion` no puede ser futura | Necesario para la alerta de 12 meses |
| `area_responsable_objeciones` y `plazo_respuesta_objeciones` (art. 12), y `usa_codigo_reutilizado` (art. 11), son obligatorios en **toda** ficha | El art. 12 dice que la información «deberá indicar con precisión» el área y los plazos. El art. 11 solo aplica si hay código reutilizado, por lo que lo obligatorio es **declarar** sí o no (como con los datos personales); el detalle es obligatorio solo si la respuesta es «sí» |
| El art. 13 e) **no duplica** el art. 12: los plazos, canales y autoridades se declaran una sola vez, en los campos del art. 12 (obligatorios para todo sistema). A los sistemas de mayor exigencia solo se les exige además `informacion_adicional.resultados_objeciones` | El literal e) pide «plazos, canales de atención, autoridades responsables y posibles resultados». Los tres primeros ya los cubre el art. 12 (`plazo_objeciones` y `plazo_respuesta_objeciones`, `contacto_objeciones`, `area_responsable_objeciones`); solo faltan los resultados posibles. La página pública muestra los datos del art. 12 en su sección de objeciones y los resultados en la de mayor exigencia |
| `tk validate` imprime qué requisitos verificó (IDs y qué se comprobó) y aclara que solo comprueba que la información esté completa | Que la persona sepa exactamente qué se revisó y qué no; evita que «OK» se lea como certificación legal |
| Un contacto que contiene «@» debe ser un correo bien formado; si no la contiene, se acepta como otro medio institucional | La directiva admite «correo y/o medio de contacto institucional», por lo que no se puede exigir correo. Riesgo: un correo mal escrito sin «@» no se detecta |

## Publicación (`tk publish`)

Implementado en `publicacion.py` y `impacto.py`. Decisiones de diseño que **no** vienen de la directiva:

| Decisión | Motivo |
|---|---|
| `tk publish` solo publica fichas que pasan `tk validate` (arts. 9, 13 y 14) | Una página pública con información faltante sería engañosa |
| Del análisis de impacto solo se publica el «Resumen publicable»; las demás secciones (riesgos, sesgos, afectaciones, mitigación, revisión humana) quedan como documentación interna | El art. 13 c) exige publicar el **resumen o principales hallazgos**; el resto es trabajo interno de la entidad |
| El resumen de `impact-assessment.md` tiene prioridad sobre `informacion_adicional.resumen_analisis_impacto` de la ficha | Evita escribir el resumen dos veces |
| Si existe `impact-assessment.md`, `tk validate` lo revisa aunque el sistema no sea de mayor exigencia | Un archivo a medio llenar no debe pasar inadvertido |
| El texto de la ficha se muestra como texto (se escapa todo el HTML) y solo los correos y las URL `http(s)` se convierten en enlaces | La ficha es texto libre y termina dentro de una página web |
| Los párrafos del resumen se separan por línea en blanco; no se interpreta Markdown (listas, negritas) | Evita una dependencia y riesgos de inyección de HTML |
| `ficha.json` es exactamente la ficha (sin campos vacíos) y se publica con su JSON Schema | Datos abiertos reutilizables y verificables |

## Control de cambios (`tk changelog`)

Implementado en `changelog.py`. Decisiones de diseño que **no** vienen de la directiva:

| Decisión | Motivo |
|---|---|
| Los cambios se guardan en `changelog.yaml`, junto a la ficha, no dentro de ella | Evita que `ficha.json` (datos abiertos) crezca y que el historial se pierda al reescribir la ficha |
| `tk changelog add` actualiza la versión y `fecha_actualizacion` de la ficha | Registrar una modificación significativa implica que la ficha se actualiza «sin dilación»; el comando recuerda actualizar los campos afectados |
| «Más de 12 meses» = pasó el aniversario de `fecha_actualizacion` (se avisa desde el día siguiente) | El art. 9 (parágrafo) pide actualizar «cada año». Es un aviso, no un error, salvo con `tk validate --estricto` |
| El historial **no se publica** en la página | El art. 22 exige incorporar los cambios en los canales oficiales, lo que se logra republicando la ficha. Publicar el historial es una mejora posible [TBD] |

## Decisiones de diseño del SDK

Implementado en `sdk/`. Nada de esto viene de la directiva, que no fija mecanismos técnicos:

| Decisión | Motivo |
|---|---|
| El texto del aviso del art. 15 es una **propuesta**, personalizable | La directiva no da un texto; debe revisarlo el equipo jurídico |
| El aviso se antepone a la primera respuesta de cada conversación y además se ofrece en `GET /aviso` | El art. 15 pide informar **antes de iniciar** la interacción; la primera respuesta es la garantía mínima y la ruta permite mostrarlo al abrir el chat. Si se olvida una conversación, se vuelve a informar |
| La bitácora falla cerrada: si no puede registrar, lanza error y no entrega la decisión | Una decisión que no se puede rastrear no se puede revisar (art. 12) |
| `ocultar` reemplaza parámetros sensibles por `[OCULTO]` | La entrada suele tener datos personales (Ley 1581 de 2012) |
| Las objeciones exigen un revisor humano identificado y una explicación | El art. 12 habla de debido proceso y de «corregir o explicar» las decisiones |
| Resultados de la revisión: `confirmada`, `corregida`, `nueva_evaluacion` | Coinciden con el ejemplo de `resultados_objeciones` del art. 13 e). La directiva no los enumera [TBD: revisión jurídica] |
| El plazo de respuesta se pasa en días hábiles (lunes a viernes) y los festivos son opcionales | El art. 12 exige publicar el plazo, no fija su duración. Sin festivos el plazo se calcula sin descontarlos (se documenta) |
| Las rutas del revisor solo existen si se configura autenticación | Nadie debe poder responder una objeción sin identificarse |
| Persistencia en SQLite (biblioteca estándar); FastAPI es un extra opcional | Sin dependencias nuevas en el núcleo. Se buscó antes una alternativa: para festivos existe el paquete `holidays`, que se admite como argumento pero no se incluye como dependencia |

Pendientes de la publicación:

- [ ] **Lenguaje claro:** que «se entiende sin conocimiento técnico» solo se puede comprobar con personas. Las pruebas automáticas verifican que no se expongan nombres de campos ni códigos internos, pero no la comprensión (Punto de control 1).
- [x] **Accesibilidad (automatizada, 2026-12-27):** axe-core 4.14.1 en Microsoft Edge (reglas WCAG 2.0/2.1/2.2 A y AA + buenas prácticas) sobre las páginas de `examples/beneficios` y `examples/chatbot`: 0 violaciones, 0 puntos por revisar. Contraste calculado según WCAG: todos los pares de colores ≥ 6,15:1 en texto (mín. 4,5) y 4,58:1 en el foco (mín. 3). Sin desbordamiento horizontal a 320 px; el primer Tab llega al enlace «Saltar al contenido» con foco visible; el árbol de accesibilidad muestra la jerarquía h1/h2/h3, `banner`/`main` y listas de definiciones correctas.
- [ ] **Accesibilidad con lector de pantalla real:** pendiente. Debe probarla una persona con NVDA, JAWS o Narrador (y idealmente una persona usuaria habitual); las pruebas automáticas cubren solo una parte de los problemas posibles.
- [ ] La directiva pide publicar «en sus sitios web oficiales y en medios apropiados» (art. 9): la herramienta genera los archivos, pero **no los sube**.
- [ ] Los textos de la página (por ejemplo, la forma de presentar las categorías del art. 13) deben revisarse con un abogado.

## Art. 6: criterios de alcance

Texto fuente: [`fuentes/directiva-007-art6.md`](fuentes/directiva-007-art6.md).

- **Definición de SDA (art. 2 f):** cualquier tecnología que asiste o sustituye el juicio de los responsables humanos (sistemas basados en reglas, regresión, análisis predictivo, aprendizaje automático, redes neuronales...). **Quedan excluidos** de esa categoría: los sistemas usados solo para generar, transmitir, manejar, procesar o almacenar datos digitales; los que solo sistematizan información a la ciudadanía (observatorios, portales de datos abiertos, estadísticas agregadas); y los sistemas de gestión, transacciones, pago y planificación administrativa.
- Las exclusiones del plan («preguntas de exclusión») **están en este literal**, no en el art. 6, y se recogen en la pregunta del criterio C2.

## Art. 13: categorías que activan la mayor exigencia

Un sistema es de mayor exigencia si se usa para **al menos una** de estas finalidades. Implementado en `clasificador.py`; lo que se guarda en la ficha es la clave (`clasificacion.categorias_mayor_exigencia`). Texto fuente: [`fuentes/directiva-007-art13.md`](fuentes/directiva-007-art13.md).

| ID | Literal | Clave | Finalidad (art. 13) |
|---|---|---|---|
| `D007-ART13-I` | (i) | `beneficios` | Evaluar, priorizar y determinar la asignación o denegación de beneficios, subsidios, apoyos, empleos o servicios |
| `D007-ART13-II` | (ii) | `riesgos` | Predecir riesgos asociados a conductas (criminalidad, reincidencia, fraude, deserción, u otras que puedan afectar derechos) |
| `D007-ART13-III` | (iii) | `perfilamiento` | Generar perfiles individuales o colectivos de personas |
| `D007-ART13-IV` | (iv) | `emociones` | Realizar inferencia de emociones |
| `D007-ART13-V` | (v) | `poblaciones_vulnerables` | Intervenir o apoyar servicios a NNA, minorías étnicas, personas con discapacidad, migrantes u otras poblaciones en situación de vulnerabilidad |
| `D007-ART13-VI` | (vi) | `diagnostico_salud` | Predecir o diagnosticar enfermedades |
| `D007-ART13-VII` | (vii) | `salud_mental` | Realizar acompañamiento a personas con enfermedades mentales |

## Art. 13: información adicional que `tk validate` exige a los sistemas de mayor exigencia

Implementado en `exigencias.py`. Los datos viven en la sección `informacion_adicional` de la ficha.

| ID | Literal | Campos que se exigen |
|---|---|---|
| `D007-ART13-A` | a) | `criterios_decision` |
| `D007-ART13-B` | b) | `explicacion_uso` |
| `D007-ART13-C` | c) | `resumen_analisis_impacto` |
| `D007-ART13-D` | d) | `medidas_mitigacion` |
| `D007-ART13-E` | e) | `resultados_objeciones`. Los plazos, canales y autoridades se exigen con los campos del art. 12 de la ficha (`D007-ART12`), sin repetirlos |
| `D007-ART13-F` | f) | `entrenamiento.usa_modelos_entrenados`; si es `true`: `tipos_de_datos`, `origen`, `medidas_sesgos` |
| `D007-ART13-P2` | Parágrafo 2 | Solo si `usa_acciones_afirmativas: true`: `justificacion_acciones_afirmativas` |

### Desviaciones respecto del plan original

| Paso del plan | Qué decía | Qué dice la directiva | Qué se hizo |
|---|---|---|---|
| 2.3 | Exigir 4 elementos (criterios, impacto, mitigación, entrenamiento) | El art. 13 exige 6 (a–f) | Se implementaron los 6, añadiendo (b) explicación del uso y (e) procedimiento de objeciones |
| 1.1 | `estado` con valores «permitidos» sin definir | 4 estados (art. 9 d) | Se usaron los 4 de la directiva, con la fecha estimada y los datos del art. 10 |
| 1.1 | Contactos: email | «correo y/o medio de contacto institucional» | Se aceptan ambos (ver decisiones de diseño) |
| 4.2 | Registrar cambios en objetivo, criterios, datos y proveedor | El art. 22 también incluye **metodologías de entrenamiento, análisis de impacto y medidas de mitigación** | Se implementaron los 7 tipos del art. 22 (`objetivos`, `criterios_decision`, `tipo_de_datos`, `proveedores`, `metodologias_entrenamiento`, `analisis_impacto`, `medidas_mitigacion`) |

## Pendientes y preguntas abiertas

**De interpretación jurídica (requieren revisión de un abogado):**

- [ ] Un sistema excluido de la categoría SDA (por ejemplo, de pagos) pero que **usa IA**, ¿queda cubierto por el criterio 1? El texto sugiere que sí (los criterios son alternativos), pero conviene confirmarlo.
- [ ] Un chatbot que usa solo RPA (sin IA) está sujeto al art. 15, pero ¿cumple alguno de los criterios del art. 6? Hoy `tk classify` lo trataría como no cubierto si no es un SDA.
- [ ] El parágrafo 2 del art. 13 habla de sistemas «en particular» del art. 13; hoy se exige la justificación a cualquier ficha de mayor exigencia que declare acciones afirmativas.
- [ ] Art. 13 c): además del resumen, se deben publicar los resultados de auditorías y evaluaciones de derechos fundamentales, si existen. El modelo solo recoge el resumen.

**De implementación:**

- [ ] `tk validate` solo avisa (no falla) si el sistema no está clasificado: un sistema de mayor exigencia sin clasificar pasa la validación.
- [ ] Art. 10: no se verifica el plazo de 3 meses para informar la descontinuación.
- [x] Art. 11 (código reutilizado) y art. 12 (área responsable y plazo de respuesta de fondo): incorporados a la ficha como obligatorios (2027-01-01).
- [x] Compatibilidad: las fichas escritas antes deben añadir `usa_codigo_reutilizado`, `area_responsable_objeciones` y `plazo_respuesta_objeciones`, y mover `informacion_adicional.procedimiento_objeciones` (ya no existe) a `resultados_objeciones`. `tk migrate` lo hace: pregunta solo lo que falta, propone lo que la ficha antigua ya decía y guarda una copia `.bak`. `tk validate` y `tk publish` lo sugieren cuando detectan una ficha antigua. Limitación: al reescribir el YAML se pierden sus comentarios (queda la copia `.bak`).
- [ ] Art. 20: evaluar una exportación que facilite diligenciar la encuesta anual del Ministerio Público.
- [ ] Los arts. 16 a 19 (solicitudes de información, entrega de código fuente, test de daño) están fuera del alcance de la herramienta.

**Para cerrar el paso 0.2:**

- [x] Obtener el texto oficial y enlazarlo aquí.
- [x] Completar los artículos 10 y 14 y los `[TBD]` de la ficha.
- [ ] Revisión por una persona con formación jurídica.
