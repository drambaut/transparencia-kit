# Matriz de requisitos — Directiva Conjunta 007 de 2025

Cada requisito tiene un ID estable (`D007-ARTn`) que se usa en pruebas, mensajes de error y documentación.

> **Estado:** borrador. La columna "Qué hará la herramienta" sale del [plan](plan.md). Todo lo marcado `[TBD]` debe contrastarse con el **texto oficial** de la directiva antes de marcar la matriz como revisada (criterio de cierre del paso 0.2). No se debe parafrasear contenido legal sin esa verificación.

| ID | Artículo | Tema (según el plan) | Qué hará la herramienta | Comando / módulo | Fase | Revisado |
|---|---|---|---|---|---|---|
| `D007-ART6` | 6 | Ámbito: ¿el sistema está cubierto? | Cuestionario (usa IA / decide o asiste decisiones / rastrea personas) y preguntas de exclusión | `tk classify` | 2.1 | [ ] |
| `D007-ART9` | 9 | Ficha algorítmica (9 campos) | Modelo Pydantic con: nombre, objetivo, función, estado, usa datos personales, tipos de datos, desarrollador, contacto objeciones, contacto información; más versión y fecha de actualización | `tk init`, `tk validate` | 1.1–1.3 | [ ] |
| `D007-ART10` | 10 | `[TBD]` | `[TBD]` | `[TBD]` | `[TBD]` | [ ] |
| `D007-ART12` | 12 | Objeciones y revisión humana | Endpoint estándar `/objeciones`: decisión → objeción → revisión → respuesta, con estado y plazo | SDK (`objeciones`) | 5.3 | [ ] |
| `D007-ART13` | 13 | Sistemas de mayor exigencia (7 categorías) | Preguntas por categoría: beneficios, predicción de riesgos, perfilamiento, emociones, poblaciones vulnerables, salud, salud mental; guarda el nivel en la ficha y lista documentos requeridos | `tk classify`, `tk validate` | 2.2–2.3 | [ ] |
| `D007-ART14` | 14 | `[TBD]` (probable relación con análisis de impacto y documentos de mayor exigencia) | `[TBD]` | `[TBD]` | `[TBD]` | [ ] |
| `D007-ART15` | 15 | Aviso en chatbots | Middleware que inserta el aviso antes del primer mensaje | SDK (`aviso`) | 5.1 | [ ] |
| `D007-ART22` | 22 | Control de cambios | Registro de cambios significativos (objetivo, criterios, datos, proveedor) y alerta si la ficha lleva más de 12 meses sin actualizar | `tk changelog` | 4.2 | [ ] |
| `D007-ART23` | 23 | Cláusulas contractuales con proveedores del Estado | Fuera del alcance v1.0; plantillas de cláusulas tipo | (posterior) | Post-1.0 | [ ] |

## Supuestos de implementación de la ficha (D007-ART9)

Implementada en `src/transparencia_kit/ficha.py`. Decisiones que **no vienen del plan** y deben verificarse:

| Supuesto | Estado |
|---|---|
| Valores permitidos de `estado`: `en_diseno`, `en_desarrollo`, `en_produccion`, `fuera_de_servicio` | `[TBD]` provisional; contrastar con el art. 9 |
| Si `usa_datos_personales` es verdadero, `tipos_de_datos` no puede estar vacío | Supuesto razonable, `[TBD]` |
| `version` con formato `MAYOR.MENOR.PARCHE` | Decisión de diseño |
| `fecha_actualizacion` no puede ser futura | Decisión de diseño (necesaria para la alerta de 12 meses, art. 22) |
| Los contactos (objeciones e información) son correos electrónicos | Según el plan; si la directiva admite otros canales (URL, teléfono), ampliar |

## Requisitos adicionales de mayor exigencia (art. 13)

Según el paso 2.3 del plan, `validate` exige además, solo para sistemas de mayor exigencia:

| ID | Requisito | Prueba esperada |
|---|---|---|
| `D007-ART13-CRIT` | Criterios de decisión | Ficha de mayor exigencia sin criterios → falla |
| `D007-ART13-IMP` | Resumen de análisis de impacto | Ficha de mayor exigencia sin análisis de impacto → falla |
| `D007-ART13-MIT` | Medidas de mitigación | Falla si falta |
| `D007-ART13-DAT` | Datos de entrenamiento | Falla si falta |

> Los sufijos (`-CRIT`, `-IMP`, `-MIT`, `-DAT`) y el artículo exacto de cada documento adicional son `[TBD]` hasta contrastar con el texto oficial.

## Pendientes para cerrar el paso 0.2

- [ ] Obtener el texto oficial de la Directiva 007 de 2025 y enlazarlo aquí.
- [ ] Completar los artículos 10 y 14 y todos los `[TBD]`.
- [ ] Revisión por una persona con formación jurídica.
- [ ] Marcar la columna "Revisado" como completa.
