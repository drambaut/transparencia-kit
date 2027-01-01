# transparencia-kit

Framework de línea de comandos y SDK para ayudar a los desarrolladores a **documentar y cumplir los requisitos de transparencia algorítmica** de la Directiva Conjunta 007 de 2025 (Colombia).

> **Estado:** funcionalidad completa según el [plan](docs/plan.md) (fases 0 a 6). Aún **no hay versión publicada**: falta la revisión jurídica de la matriz y de los textos, las pruebas con personas usuarias (incluido lector de pantalla) y el lanzamiento. Ver «Pendientes antes del 1.0.0» en [`docs/plan.md`](docs/plan.md).

## Aviso legal

Esta herramienta **ayuda a documentar** un sistema algorítmico; **no certifica cumplimiento legal**. El resultado de `transparencia-kit` no sustituye la revisión de un profesional jurídico. Se recomienda validar siempre con asesoría legal.

## Objetivo

Que un desarrollador pueda, en minutos:

1. Saber si su sistema está cubierto por la directiva y si es de mayor exigencia (`classify`).
2. Crear y validar su ficha algorítmica (`init`, `validate`).
3. Publicar una página pública y datos abiertos (`publish`).
4. Verificar el cumplimiento en cada pull request (GitHub Action) y mantener la ficha al día (`changelog`).
5. En tiempo de ejecución, cumplir el aviso del chatbot, la bitácora de decisiones y las objeciones con revisión humana (SDK).

**¿Primera vez?** Siga la [guía de inicio rápido (10 minutos)](docs/inicio-rapido.md).

## Uso rápido

```bash
tk init                    # crea algorithm-card.yaml respondiendo preguntas (art. 9)
tk classify                # ¿está cubierto (art. 6)? ¿es de mayor exigencia (art. 13)?
tk impact init             # si es de mayor exigencia: plantilla del análisis de impacto (art. 14)
tk validate                # revisa la ficha y lo que exige su nivel; lista lo verificado; salida 0 o 1
tk migrate                 # actualiza una ficha escrita antes de los arts. 11 y 12 (guarda copia .bak)
tk changelog add           # registra un cambio significativo (art. 22) y actualiza la ficha
tk changelog list          # muestra los cambios y avisa si la ficha lleva más de 12 meses sin actualizar
tk publish                 # genera public/index.html (página) y public/ficha.json (datos abiertos)
```

Todos los comandos aceptan la ruta de la ficha o de su carpeta (por defecto, `algorithm-card.yaml`
en el directorio actual). `tk publish` solo publica fichas que pasan `tk validate`. Hay ejemplos
ficticios en [`examples/`](examples/): un chatbot, un sistema de asignación de subsidios (mayor
exigencia) y una aplicación FastAPI con el SDK.

## Integración continua

La acción de este repositorio ejecuta `tk validate` en cada pull request (falla si la ficha está
incompleta y avisa si está desactualizada):

```yaml
- uses: actions/checkout@v4
- uses: <organizacion>/transparencia-kit@v1   # reemplace por la ubicación real de la acción
  with:
    ruta: .
```

## SDK de ejecución

```bash
pip install "transparencia-kit[fastapi]"
```

Aviso de sistema automatizado (art. 15), bitácora de decisiones (`@log_decision`) y objeciones con
revisión humana (art. 12). Ver la [guía del SDK](docs/sdk.md) y
[`examples/sdk-fastapi`](examples/sdk-fastapi).

## Desarrollo

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (en Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"
pytest                         # incluye el umbral de cobertura (>= 95 %)
ruff check .
```

## Documentación

- [Inicio rápido (10 minutos)](docs/inicio-rapido.md)
- [SDK de ejecución](docs/sdk.md)
- [Ejemplos](examples/README.md)
- [Plan del proyecto](docs/plan.md)
- [Matriz de requisitos](docs/requisitos.md): artículo de la directiva → funcionalidad

## Licencia

MIT. Ver [LICENSE](LICENSE).
