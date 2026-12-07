# OT Tank Lab

Laboratorio educativo local de ciberseguridad industrial. Simula un tanque, un PLC HTTP, una pantalla SCADA, un operador legítimo y un bot de demostración. No implementa un PLC real ni debe conectarse a una red industrial.

## Misión 1: escritura sin autorización

El endpoint `POST /api/setpoint` acepta una escritura sin autenticar al cliente. El bot de la misión repite una escritura fija a `95%` cada tres segundos, exclusivamente contra `127.0.0.1:8000`. El operador alterna entre `50%` y `70%` cada quince segundos. La discrepancia aparece en rojo en el SCADA.

El comportamiento vulnerable es intencional y solo existe para el ejercicio. La API valida el rango del setpoint, pero aún no valida la identidad o autorización del escritor. Los tests muestran el comportamiento actual; las misiones posteriores deberán añadir pruebas de aceptación que comprueben las defensas. `.env.example` está reservado para la misión de secretos y aún no lo consume la aplicación.

## Ejecutar en Windows

Requiere Python 3.11 o posterior.

1. Crea y activa un entorno virtual:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Instala el proyecto y sus dependencias de desarrollo:

   ```powershell
   python -m pip install -e ".[dev]"
   ```

3. En una terminal, inicia la planta y abre <http://127.0.0.1:8000>:

   ```powershell
   python -m app
   ```

4. En dos terminales adicionales, con el entorno virtual activo, inicia el operador y el bot:

   ```powershell
   python -m app.operator
   ```

   ```powershell
   python -m app.attacker
   ```

Detén cada proceso con `Ctrl+C`. Los tres clientes solo usan el loopback local; no cambies el host a `0.0.0.0` ni apuntes el bot a otro servicio.

## Estructura

- `app/main.py`: API HTTP y dinámica simplificada del nivel.
- `app/operator.py`: cliente autorizado simulado que actualiza la referencia.
- `app/attacker.py`: cliente didáctico fijo para la vulnerabilidad de la misión.
- `app/static/`: pantalla SCADA, tendencia e historial de escrituras.
- `tests/`: pruebas del estado inicial de la misión.
- `.github/workflows/ci.yml`: pruebas en GitHub Actions para PR y cambios en `main`.

## Progresión sugerida

1. Git, ramas, HTTP, JSON, procesos y lectura de logs.
2. Misión 1: identificar escrituras sin autorización y proteger el endpoint.
3. Secretos: retirar credenciales ficticias del código, cargarlas desde el entorno, rotarlas y añadir detección de secretos al CI. `.env` está ignorado; nunca subir credenciales reales.
4. Validación y manejo de errores; después, límites de frecuencia y auditoría.
5. Añadir MQTT con un broker local y comparar identidad, autorización y transporte entre protocolos.
6. Más adelante, OPC UA o Modbus en redes de laboratorio aisladas, explicando las diferencias y límites de seguridad de cada protocolo.

Mantén cada misión acotada: objetivo de aprendizaje, evidencia observable, arreglo, prueba que lo verifica y una breve explicación de lo aprendido. Se pueden añadir ejercicios de análisis de logs, revisión de cambios y respuesta a incidentes, además de programación.

## Demo pública en Render

La rama `render-public` está destinada a la demo pública. Render recibe `HOST=0.0.0.0` y configura `PORT`; la aplicación escucha en ese puerto. `PUBLIC_READ_ONLY=true` bloquea con HTTP 403 las escrituras a `/api/setpoint` y `/api/operator-intent`. `PUBLIC_DEMO=true` ejecuta la simulación del operador y el bot dentro del proceso, por lo que la página puede mostrar el estado comprometido sin exponer el endpoint vulnerable. El laboratorio local conserva la misión de escritura sin autenticación.

El archivo `render.yaml` configura un Web Service gratuito desde `render-public`, con despliegue automático al recibir cambios en esa rama. El nivel gratuito puede suspender el servicio tras inactividad y la simulación se reinicia al volver a arrancar.

## GitHub y aislamiento

Actions ejecuta pruebas; no despliega pull requests ni usa un runner persistente. En GitHub, protege `main` con pull request obligatorio y el check `Lab checks / tests`; esa regla se configura en la página del repositorio. Activa secret scanning y push protection si están disponibles.

No conectes un self-hosted runner con acceso a tu equipo o red doméstica a un repositorio público que acepte pull requests: el código de un PR puede ejecutar comandos en el runner. Para una futura demostración automatizada, usa una VM o runner efímero desechable, sin secretos, con red aislada y sin acceso a la LAN; nunca despliegues automáticamente código no revisado a una máquina persistente.