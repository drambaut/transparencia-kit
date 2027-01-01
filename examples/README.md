# Ejemplos

Todas las entidades, personas y datos son **ficticios**.

| Carpeta | Qué muestra | Cómo probarlo |
|---|---|---|
| [`chatbot/`](chatbot) | Asistente virtual de trámites: ficha básica (art. 9, 11, 12). | `tk validate examples/chatbot` |
| [`beneficios/`](beneficios) | Asignación de subsidios, sistema de **mayor exigencia**: ficha con información adicional (art. 13), análisis de impacto (art. 14) y código reutilizado (art. 11). | `tk validate examples/beneficios` y `tk publish examples/beneficios --salida /tmp/beneficios` |
| [`ficha-rota/`](ficha-rota) | Ficha incompleta a propósito, para comprobar que la integración continua falla. | `tk validate examples/ficha-rota` (sale con 1) |
| [`sdk-fastapi/`](sdk-fastapi) | SDK en tiempo de ejecución: aviso del chatbot, bitácora de decisiones y objeciones con revisión humana. | Ver su README |

Recorrido completo con el ejemplo del chatbot (copie la carpeta para no modificar el original):

```bash
cp -r examples/chatbot /tmp/mi-sistema && cd /tmp/mi-sistema
tk classify          # responda a las preguntas
tk validate
tk publish           # crea public/index.html y public/ficha.json
tk changelog add --tipo objetivos --descripcion "Ahora también orienta sobre pagos"
```
