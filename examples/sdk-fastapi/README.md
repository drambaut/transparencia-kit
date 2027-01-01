# Ejemplo: SDK con FastAPI

Aplicación de una entidad **ficticia** que usa el SDK de `transparencia-kit` de punta a punta:

1. **Aviso del chatbot (art. 15):** `GET /aviso` da el texto para mostrarlo al abrir el chat, y
   `POST /chat` antepone el aviso a la primera respuesta de cada conversación.
2. **Bitácora de decisiones:** `POST /decision` calcula una prioridad y la registra con
   `@log_decision` (sin guardar el documento de identidad) y devuelve el `decision_id`.
3. **Objeciones y revisión humana (art. 12):** la persona afectada presenta una objeción con el
   `decision_id`; un revisor la revisa y responde.

```bash
pip install "transparencia-kit[fastapi]" uvicorn
REVISOR_TOKEN="un-secreto-largo" uvicorn app:app --reload
# documentación interactiva en http://127.0.0.1:8000/docs
```

```bash
curl -s localhost:8000/aviso
curl -s -X POST localhost:8000/chat -H 'content-type: application/json' \
     -d '{"conversacion_id":"c1","mensaje":"Hola"}'
curl -s -X POST localhost:8000/decision -H 'content-type: application/json' \
     -d '{"documento":"123","ingresos_mensuales":900000,"personas_en_el_hogar":3}'
curl -s -X POST localhost:8000/objeciones -H 'content-type: application/json' \
     -d '{"decision_id":"<ID>","motivo":"Mis ingresos cambiaron","contacto":"ana@example.org"}'
curl -s -X POST localhost:8000/objeciones/<ID_OBJECION>/respuesta \
     -H "x-revisor-token: un-secreto-largo" -H 'content-type: application/json' \
     -d '{"resultado":"corregida","respuesta":"Se actualizó su ingreso."}'
```

El plazo de respuesta (10 días hábiles) debe coincidir con el `plazo_respuesta_objeciones` de la
ficha del sistema. La prueba `tests/test_sdk_ejemplo.py` ejecuta este flujo completo.
