# Inicio rápido (10 minutos)

Esta guía lleva a un desarrollador desde cero hasta una ficha validada y publicada. No necesita
conocimientos jurídicos, pero **la herramienta ayuda a documentar y no certifica cumplimiento
legal**: pida siempre una revisión jurídica antes de publicar.

## 0. Instalar (1 minuto)

Requiere Python 3.11 o superior.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install transparencia-kit       # o, desde el repositorio: pip install -e ".[dev]"
tk --help
```

> Mientras el paquete no esté publicado en PyPI, instale desde el repositorio con
> `pip install .` (o `pip install -e ".[dev]"` si va a desarrollar).

## 1. Crear la ficha (3 minutos)

```bash
tk init
```

Responda las preguntas en lenguaje sencillo. Se crea `algorithm-card.yaml` con lo que pide el
artículo 9 de la directiva (nombre, objetivo, función, estado, datos, desarrollador, contactos),
más la declaración sobre **código reutilizado** (art. 11) y el **área responsable y los plazos de
las objeciones** (art. 12).

## 2. Clasificar el sistema (2 minutos)

```bash
tk classify
```

Responde dos preguntas: ¿la directiva cubre el sistema (art. 6)? y ¿es de *mayor exigencia*
(art. 13: beneficios, riesgos, perfilamiento, emociones, poblaciones vulnerables, salud, salud
mental)? El resultado se guarda en la ficha y el comando le dice qué documentos faltan.

### Si es de mayor exigencia

```bash
tk impact init       # crea impact-assessment.md (art. 14)
```

Complete cada sección, sobre todo el **«Resumen publicable»**: es lo único del análisis que se
publica. Añada también en la ficha la sección `informacion_adicional` (criterios de decisión,
explicación del uso, medidas de mitigación, resultados de las objeciones, entrenamiento). Los
ejemplos de [`examples/beneficios`](../examples/beneficios) muestran cómo queda.

## 3. Validar (1 minuto)

```bash
tk validate
```

Sale con código `0` si todo está completo y con `1` si falta algo. El mensaje lista, con su ID
(`D007-ARTn`), cada requisito verificado o incumplido. **Comprueba que la información esté
completa, no que sea correcta.**

Si su ficha es anterior a los artículos 11 y 12, `tk migrate` la actualiza preguntando solo lo que
falta.

## 4. Publicar (1 minuto)

```bash
tk publish
```

Genera `public/index.html` (página en lenguaje claro y accesible) y `public/ficha.json` (datos
abiertos). **La herramienta no sube los archivos:** publíquelos en el sitio web oficial de la
entidad (art. 9).

## 5. Mantener al día (art. 22)

Cuando cambie algo significativo (objetivos, criterios de decisión, datos, proveedores,
metodologías de entrenamiento, análisis de impacto o medidas de mitigación):

```bash
tk changelog add --tipo proveedores --descripcion "Nuevo proveedor del modelo" --version 1.1.0
tk validate && tk publish
```

`tk validate` avisa si la ficha lleva **más de 12 meses sin actualizar**.

## 6. Validar en cada pull request

Copie este archivo en `.github/workflows/transparencia.yml` de su repositorio:

```yaml
name: Transparencia algorítmica
on: [pull_request]
permissions:
  contents: read
jobs:
  ficha:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: <organizacion>/transparencia-kit@v1   # reemplace por la ubicación real de la acción
        with:
          ruta: .            # carpeta de algorithm-card.yaml
          estricto: "false"  # "true": los avisos también hacen fallar el PR
```

Los avisos (ficha sin clasificar o desactualizada) aparecen como advertencias destacadas en la
ejecución.

## 7. En tiempo de ejecución: el SDK

Para chatbots (aviso, art. 15), decisiones trazables y objeciones con revisión humana (art. 12),
vea la [guía del SDK](sdk.md) y el ejemplo [`examples/sdk-fastapi`](../examples/sdk-fastapi).

## Qué hacer después

- Revisión jurídica de la ficha y de los textos de la página pública.
- Probar la página con una persona que use lector de pantalla.
- Pedir a una persona **no técnica** que lea la página y anotar qué no entendió.
