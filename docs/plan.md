# Plan: framework de transparencia algorítmica (Directiva Conjunta 007 de 2025)

Nombre de trabajo: **`transparencia-kit`**
Stack sugerido: Python 3.11+, Typer (CLI), Pydantic (validación), Jinja2 (plantillas), pytest (pruebas).
Duración estimada: 2 semanas de vacaciones + mejoras posteriores.

> Regla del plan: no se avanza al siguiente paso hasta que el paso actual pase su prueba.

## Estado de la implementación

| Fase | Estado |
|---|---|
| 0 · Preparación | Hecha; falta la revisión jurídica de la matriz (paso 0.2) |
| 1 · Ficha | Hecha |
| 2 · Clasificador | Hecha |
| 3 · Publicación | Hecha; falta revisión jurídica de los textos y prueba con lector de pantalla |
| 4 · Integración continua | Hecha en código. El workflow y la acción **no se han ejecutado en GitHub**: se probaron su estructura y el script de validación en local |
| 5 · SDK | Hecha (aviso, bitácora, objeciones, ejemplo FastAPI) |
| 6 · Cierre | Documentación hecha; instalación limpia y recorrido `init → classify → validate → publish` verificados en local |

### Pendientes antes del 1.0.0 (no son de código)

- [ ] **Punto de control 1:** que 1–2 desarrolladores usen `init`, `classify` y `validate` y anotar qué no entendieron.
- [ ] Revisión por una persona con formación jurídica (matriz de requisitos, textos de la página y texto del aviso del art. 15).
- [ ] Prueba de la página pública con lector de pantalla real (NVDA, JAWS o Narrador).
- [ ] Ejecutar el workflow de CI y la acción en GitHub (primer pull request).
- [ ] **Punto de control 2:** publicar `0.1.0` en GitHub (y opcionalmente PyPI) y recoger comentarios. Reemplazar `<organizacion>` en los ejemplos de la acción.
- [ ] Lanzamiento `1.0.0`: «alguien externo lo usa sin ayuda».

---

## Fase 0 · Preparación (medio día)

**Paso 0.1 — Repositorio base**
- Construir: repo con `src/`, `tests/`, `examples/`, `README.md`, licencia (MIT o Apache 2.0) y pytest configurado.
- Probar: `pytest` corre sin errores (aunque haya 0 pruebas).
- Listo cuando: el proyecto se instala con `pip install -e .`.

**Paso 0.2 — Matriz de requisitos**
- Construir: un archivo `docs/requisitos.md` que liste cada artículo usado (6, 9, 10, 12, 13, 14, 15, 22, 23) y qué hará la herramienta con él.
- Probar: cada requisito tiene un ID (ej. `D007-ART9`) que luego aparecerá en pruebas y mensajes.
- Listo cuando: la matriz está completa y revisada.

---

## Fase 1 · Núcleo: la ficha algorítmica (días 1–3)

**Paso 1.1 — Modelo de la ficha**
- Construir: modelo Pydantic con los 9 campos del art. 9 (nombre, objetivo, función, estado, usa datos personales, tipos de datos, desarrollador, contacto objeciones, contacto información) + versión y fecha de actualización.
- Probar: pruebas unitarias con una ficha válida y varias inválidas (campo faltante, estado no permitido, email mal formado).
- Listo cuando: todas las fichas inválidas fallan con un mensaje claro en español.

**Paso 1.2 — Archivo YAML**
- Construir: lectura y escritura de `algorithm-card.yaml`.
- Probar: cargar → guardar → cargar devuelve el mismo contenido.
- Listo cuando: `examples/chatbot/algorithm-card.yaml` carga sin errores.

**Paso 1.3 — Comando `init` y `validate`**
- Construir: `tk init` crea una ficha con preguntas interactivas; `tk validate` revisa la ficha y devuelve código de salida 0 o 1.
- Probar: pruebas de CLI con `CliRunner` (ficha correcta → 0; incompleta → 1).
- Listo cuando: un desarrollador puede crear y validar una ficha en menos de 5 minutos.

---

## Fase 2 · Clasificador (días 4–5)

**Paso 2.1 — ¿Está cubierto? (art. 6)**
- Construir: cuestionario de 3 preguntas (usa IA / decide o asiste decisiones / rastrea personas) + preguntas de exclusión.
- Probar: tabla de casos (chatbot, portal de datos abiertos, sistema de pagos, app de rastreo) con resultado esperado.
- Listo cuando: todos los casos de la tabla dan el resultado correcto.

**Paso 2.2 — ¿Es de mayor exigencia? (art. 13)**
- Construir: preguntas sobre las 7 categorías (beneficios, predicción de riesgos, perfilamiento, emociones, poblaciones vulnerables, salud, salud mental).
- Probar: casos de prueba por cada categoría + uno que no aplica.
- Listo cuando: `tk classify` guarda el resultado en la ficha y lista los documentos requeridos.

**Paso 2.3 — Validación según nivel**
- Construir: si el sistema es de mayor exigencia, `validate` exige además criterios de decisión, resumen de análisis de impacto, medidas de mitigación y datos de entrenamiento.
- Probar: ficha de mayor exigencia sin análisis de impacto → falla.
- Listo cuando: el nivel de exigencia cambia lo que se valida.

> **Punto de control 1:** pedir a 1–2 desarrolladores que usen `init`, `classify` y `validate` en un proyecto real o de ejemplo. Anotar qué preguntas no entendieron.

---

## Fase 3 · Publicación (días 6–7)

**Paso 3.1 — Página pública**
- Construir: `tk publish` genera `public/index.html` legible (lenguaje claro, accesible) y `public/ficha.json` (datos abiertos).
- Probar: snapshot test del HTML generado + validar que el JSON coincide con el esquema.
- Listo cuando: la página se entiende sin conocimiento técnico.

**Paso 3.2 — Plantilla de análisis de impacto**
- Construir: `tk impact init` crea `impact-assessment.md` con secciones (riesgos, sesgos, afectaciones diferenciadas, mitigación, revisión humana) y un resumen publicable.
- Probar: `validate` detecta secciones vacías.
- Listo cuando: el resumen aparece en la página pública.

---

## Fase 4 · Integración continua (días 8–9)

**Paso 4.1 — GitHub Action**
- Construir: acción que ejecuta `tk validate` en cada pull request.
- Probar: un PR de ejemplo con ficha rota falla; uno correcto pasa.
- Listo cuando: funciona en el repo de ejemplo.

**Paso 4.2 — Control de cambios (art. 22)**
- Construir: `tk changelog` registra cambios significativos (objetivo, criterios, datos, proveedor) y alerta si la ficha tiene más de 12 meses sin actualizar.
- Probar: ficha con fecha antigua → advertencia.
- Listo cuando: la advertencia aparece en CI.

> **Punto de control 2:** publicar versión `0.1.0` en GitHub (y opcionalmente PyPI). Compartir con una comunidad de desarrolladores o GovTech y recoger comentarios.

---

## Fase 5 · SDK de ejecución (días 10–12)

**Paso 5.1 — Aviso en chatbots (art. 15)**
- Construir: función/middleware que inserta el aviso antes del primer mensaje.
- Probar: la primera respuesta siempre contiene el aviso.
- Listo cuando: hay ejemplo funcional con FastAPI.

**Paso 5.2 — Bitácora de decisiones**
- Construir: decorador `@log_decision` que guarda entrada, salida, versión del modelo y fecha.
- Probar: cada llamada decorada genera un registro.
- Listo cuando: los registros se pueden consultar por ID de decisión.

**Paso 5.3 — Objeciones y revisión humana (art. 12)**
- Construir: endpoint estándar `/objeciones` que recibe el ID de decisión y crea una solicitud de revisión con estado y plazo.
- Probar: flujo completo: decisión → objeción → revisión → respuesta.
- Listo cuando: el ejemplo funciona de punta a punta.

---

## Fase 6 · Cierre del producto (días 13–14)

**Paso 6.1 — Documentación**
- Guía de inicio rápido (10 minutos), dos ejemplos completos (chatbot y asignación de beneficios), tabla de artículo → funcionalidad.

**Paso 6.2 — Aviso legal**
- Dejar claro en el README que la herramienta ayuda a documentar y no certifica cumplimiento; recomendar revisión jurídica.

**Paso 6.3 — Lanzamiento `1.0.0`**
- Probar: instalación limpia en un entorno nuevo y recorrido completo `init → classify → validate → publish`.
- Listo cuando: alguien externo lo usa sin ayuda.

---

## Después de las vacaciones (opcional)

- Cláusulas contractuales tipo para proveedores del Estado (art. 23).
- SDK en TypeScript/Express.
- Panel web para gestionar varios sistemas de una entidad.
- Módulos extra: Ley 1581 / Circular 002 de la SIC y, si avanza, el PL 025 de 2026.

---

## Resumen de hitos

| Hito | Día | Entregable |
|---|---|---|
| Núcleo | 3 | Ficha + `init` + `validate` |
| Clasificador | 5 | `classify` + validación por nivel |
| Publicación | 7 | Página pública + análisis de impacto |
| v0.1.0 | 9 | GitHub Action + changelog |
| SDK | 12 | Aviso, bitácora, objeciones |
| v1.0.0 | 14 | Documentación y lanzamiento |
