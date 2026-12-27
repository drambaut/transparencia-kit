# transparencia-kit

Framework de línea de comandos y SDK para ayudar a los desarrolladores a **documentar y cumplir los requisitos de transparencia algorítmica** de la Directiva Conjunta 007 de 2025 (Colombia).

> **Estado:** en construcción (Fase 0 del [plan](docs/plan.md)). Aún no hay comandos disponibles.

## Aviso legal

Esta herramienta **ayuda a documentar** un sistema algorítmico; **no certifica cumplimiento legal**. El resultado de `transparencia-kit` no sustituye la revisión de un profesional jurídico. Se recomienda validar siempre con asesoría legal.

## Objetivo

Que un desarrollador pueda, en minutos:

1. Saber si su sistema está cubierto por la directiva y si es de mayor exigencia (`classify`).
2. Crear y validar su ficha algorítmica (`init`, `validate`).
3. Publicar una página pública y datos abiertos (`publish`).
4. Verificar el cumplimiento en CI y, en tiempo de ejecución, cumplir avisos, bitácora y objeciones (SDK).

## Desarrollo

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (en Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"
pytest                         # incluye el umbral de cobertura (>= 95 %)
ruff check .
```

## Documentación

- [Plan del proyecto](docs/plan.md)
- [Matriz de requisitos](docs/requisitos.md): artículo de la directiva → funcionalidad

## Licencia

MIT. Ver [LICENSE](LICENSE).
