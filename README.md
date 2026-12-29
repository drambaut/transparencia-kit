# transparencia-kit

Framework de línea de comandos y SDK para ayudar a los desarrolladores a **documentar y cumplir los requisitos de transparencia algorítmica** de la Directiva Conjunta 007 de 2025 (Colombia).

> **Estado:** en construcción (Fases 0 a 3 del [plan](docs/plan.md) implementadas). Aún no hay versión publicada; faltan la integración continua, el SDK de ejecución y la documentación de cierre.

## Aviso legal

Esta herramienta **ayuda a documentar** un sistema algorítmico; **no certifica cumplimiento legal**. El resultado de `transparencia-kit` no sustituye la revisión de un profesional jurídico. Se recomienda validar siempre con asesoría legal.

## Objetivo

Que un desarrollador pueda, en minutos:

1. Saber si su sistema está cubierto por la directiva y si es de mayor exigencia (`classify`).
2. Crear y validar su ficha algorítmica (`init`, `validate`).
3. Publicar una página pública y datos abiertos (`publish`).
4. Verificar el cumplimiento en CI y, en tiempo de ejecución, cumplir avisos, bitácora y objeciones (SDK).

## Uso rápido

```bash
tk init                    # crea algorithm-card.yaml respondiendo preguntas (art. 9)
tk classify                # ¿está cubierto (art. 6)? ¿es de mayor exigencia (art. 13)?
tk impact init             # si es de mayor exigencia: plantilla del análisis de impacto (art. 14)
tk validate                # revisa la ficha y lo que exige su nivel; código de salida 0 o 1
tk publish                 # genera public/index.html (página) y public/ficha.json (datos abiertos)
```

Todos los comandos aceptan la ruta de la ficha o de su carpeta (por defecto, `algorithm-card.yaml`
en el directorio actual). `tk publish` solo publica fichas que pasan `tk validate`. Hay dos ejemplos
ficticios en [`examples/`](examples/): un chatbot y un sistema de asignación de subsidios.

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
