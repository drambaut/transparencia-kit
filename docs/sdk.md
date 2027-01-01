# SDK de ejecución

Cumplimiento **en tiempo de ejecución** de dos artículos de la directiva. Ayuda a operar el
cumplimiento; no lo certifica. Instalación:

```bash
pip install transparencia-kit                # aviso, bitácora y objeciones
pip install "transparencia-kit[fastapi]"     # además, las rutas FastAPI
```

| Pieza | Requisito | Módulo |
|---|---|---|
| Aviso de sistema automatizado en chatbots | `D007-ART15` | `transparencia_kit.sdk.aviso` |
| Bitácora de decisiones (`@log_decision`) | trazabilidad para `D007-ART12` y `D007-ART22` | `transparencia_kit.sdk.bitacora` |
| Objeciones y revisión humana | `D007-ART12` | `transparencia_kit.sdk.objeciones` |
| Rutas FastAPI (`/aviso`, `/objeciones`) | `D007-ART12`, `D007-ART15` | `transparencia_kit.sdk.web` |

Ejemplo completo y ejecutable: [`examples/sdk-fastapi`](../examples/sdk-fastapi).

## Aviso del chatbot (art. 15)

El artículo exige informar **antes de iniciar la interacción**, de forma clara, visible y en
lenguaje comprensible, que la persona interactúa con un sistema automatizado.

```python
from transparencia_kit.sdk import AvisoChatbot, con_aviso

aviso = AvisoChatbot()            # o AvisoChatbot("Su texto propio")

@con_aviso(aviso)                 # parámetro «conversacion_id» por defecto
def responder(conversacion_id: str, mensaje: str) -> str:
    return generar_respuesta(mensaje)
```

- La **primera respuesta de cada conversación** lleva el aviso por delante; las siguientes no.
- Sin identificador de conversación, el aviso se antepone siempre. Si una conversación antigua se
  olvida de la memoria, se vuelve a informar: el fallo es siempre por informar de más.
- Muestre además el aviso al **abrir** el chat: `GET /aviso` (FastAPI) o `aviso.texto`.
- El texto por defecto **no proviene de la directiva**: es una propuesta que debe revisar su
  equipo jurídico.

## Bitácora de decisiones

```python
from transparencia_kit.sdk import Bitacora, decision_actual, log_decision

bitacora = Bitacora("bitacora.sqlite")      # sin ruta: en memoria (se pierde al cerrar)

@log_decision(bitacora, version_modelo="2.1.0", ocultar=("documento",))
def calcular_puntaje(documento: str, ingresos: float) -> float: ...

puntaje = calcular_puntaje("123", 1_500_000.0)
decision_id = decision_actual()             # entréguelo a la persona afectada
bitacora.obtener(decision_id)               # entrada, salida, versión del modelo y fecha
```

- Funciona con funciones síncronas y `async`. El valor devuelto no cambia.
- Guarda **entrada, salida, versión del modelo y fecha (UTC)** bajo un ID único.
- `ocultar` reemplaza por `[OCULTO]` los parámetros sensibles: la entrada suele contener datos
  personales (Ley 1581 de 2012). Proteja el archivo con los controles de acceso de su entidad.
- Si la función falla no se registra nada. **Si la bitácora falla, se lanza `ErrorBitacora` y la
  decisión no se entrega sin registro:** una decisión que no se puede rastrear no se puede revisar.

## Objeciones y revisión humana (art. 12)

Flujo: **decisión → objeción → revisión → respuesta**.

```python
from transparencia_kit.sdk import GestorObjeciones, RepositorioObjeciones

gestor = GestorObjeciones(
    bitacora,
    plazo_respuesta_dias_habiles=10,                       # = plazo_respuesta_objeciones de la ficha
    repositorio=RepositorioObjeciones("objeciones.sqlite"),
    festivos=holidays.Colombia(),                          # opcional, ver abajo
)

objecion = gestor.presentar(decision_id, "El puntaje no refleja mi ingreso", "ana@example.org")
gestor.iniciar_revision(objecion.id, "Carlos Ruiz")        # revisor humano
gestor.responder(objecion.id, "Carlos Ruiz", "corregida", "Se actualizó su ingreso.")
```

- Estados: `recibida` → `en_revision` → `resuelta`. Resultados: `confirmada`, `corregida` o
  `nueva_evaluacion`. Una objeción resuelta no puede modificarse.
- La respuesta exige **un revisor identificado y una explicación** (debido proceso).
- `gestor.vencidas()` lista las objeciones sin resolver cuyo plazo ya pasó.
- **Plazo:** el art. 12 exige *publicar* el plazo de respuesta pero no fija su duración. Use el
  mismo que declara en `plazo_respuesta_objeciones` de la ficha. Los días hábiles son de lunes a
  viernes; **si no indica `festivos`, no se descuentan.** Acepta cualquier objeto que soporte
  `fecha in festivos` (por ejemplo `holidays.Colombia()` del paquete `holidays`, que no se incluye
  como dependencia).

### Rutas FastAPI

```python
from fastapi import FastAPI
from transparencia_kit.sdk.web import crear_router_aviso, crear_router_objeciones

app = FastAPI()
app.include_router(crear_router_aviso(aviso))
app.include_router(crear_router_objeciones(gestor, dependencia_revisor=revisor_autenticado))
```

| Ruta | Quién | Qué hace |
|---|---|---|
| `GET /aviso` | pública | Texto del aviso, para mostrarlo al abrir el chat. |
| `POST /objeciones` | pública | Presenta una objeción (`decision_id`, `motivo`, `contacto`). Devuelve 201. |
| `GET /objeciones/{id}` | pública, con el ID como llave | Estado, plazo y respuesta (sin el contacto). |
| `GET /objeciones` | revisor | Objeciones sin resolver. |
| `POST /objeciones/{id}/revision` | revisor | Inicia la revisión. |
| `POST /objeciones/{id}/respuesta` | revisor | Responde con `resultado` y `respuesta`. |

**Seguridad:** las rutas del revisor **solo existen** si se pasa `dependencia_revisor` (una
dependencia de FastAPI que autentica y devuelve el nombre de la persona). Sin ella, nadie puede
responder una objeción. Las rutas públicas deben protegerse contra abuso (límite de peticiones) en
su infraestructura. Los códigos de error: 404 (no existe), 409 (estado incorrecto), 422 (dato
inválido); los mensajes están en español y citan `D007-ART12`.

## Limitaciones conocidas

- Persistencia en SQLite de un solo nodo; para varios servidores implemente su propio almacén con
  la misma interfaz (`registrar`/`obtener`, `guardar`/`obtener`/`listar`).
- No notifica a la persona por correo: solo guarda su contacto.
- No valida que el plazo del gestor coincida con el de la ficha.
