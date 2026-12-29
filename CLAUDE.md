# transparencia-kit

Framework (CLI `tk` + SDK) para ayudar a desarrolladores a **documentar y cumplir la transparencia algorítmica** de la Directiva Conjunta 007 de 2025 (Colombia). La herramienta ayuda a documentar; **no certifica cumplimiento legal**.

## Fuente de verdad
- Plan por fases: `docs/plan.md`. Regla: no avanzar al siguiente paso hasta que el actual pase su prueba.
- Texto oficial de la directiva: `docs/fuentes/directiva-conjunta-007-2025.pdf` (y `.txt` extraído, útil para buscar). Ante cualquier duda legal, el texto manda sobre el plan.
- Matriz artículo → funcionalidad: `docs/requisitos.md`. Cada requisito tiene un ID (`D007-ARTn`) que debe aparecer en pruebas y mensajes de error.

## Reglas específicas del dominio
- No inventar contenido legal: si un artículo no está verificado contra el texto oficial, marcarlo `[TBD]`.
- Mensajes de error y salida para el usuario, en español claro (el público incluye personas no técnicas).
- Cada validación que falle debe citar el ID del requisito incumplido.

## Comandos
- Instalar: `pip install -e ".[dev]"`
- Pruebas (con umbral de cobertura 95 %): `pytest`
- Lint: `ruff check .`

## Convenciones
- Python 3.11+, layout `src/`, Typer (CLI), Pydantic (modelos), Jinja2 (plantillas).
- Commits atómicos y convencionales (`feat:`, `fix:`, `docs:`, `test:`, `chore:`); cada commit pasa pruebas y lint.
