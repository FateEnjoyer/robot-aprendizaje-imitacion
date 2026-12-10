# Problemas y soluciones

Formato: **síntoma** → causa → solución.

## Movimiento y modelo

### El robot hace la tarea pero a tirones cada ~3 s
- **Causa:** ACT predice un tramo de 100 acciones (`chunk_size`) y, por defecto, lo ejecuta entero (`n_action_steps: 100`) antes de volver a mirar. Al pasar de un tramo a otro hay un salto y una pausa mientras calcula.
- **Solución (sin reentrenar):** en `lerobot-rollout`
  ```
  --interpolation_multiplier=2 --policy.n_action_steps=1 --policy.temporal_ensemble_coeff=0.01
  ```
  La interpolación manda órdenes a 60 Hz. El *temporal ensembling* recalcula en cada paso y promedia los tramos que se solapan; la inferencia tarda ~15 ms en la RTX 4060, así que cabe en los 33 ms de cada paso.

### Tembleque al acercarse a coger el cubo
- **Causa:** es la fase en la que el modelo depende más de la imagen, y las cámaras daban fotogramas negros o con franjas (ver «Cámaras»). Otras causas posibles: demostraciones con microcorrecciones o entrenamiento corto.
- **Solución:** cámaras conectadas directamente al portátil. Mejora clara.

### Modelos que no aprenden la tarea (hackathon)
- **Causa:** 30-40 demostraciones poco consistentes en una tarea con varias formas válidas de hacerla. La prueba offline mostró que el modelo predecía casi lo mismo ignorando las demostraciones.
- **Solución:** demostraciones muy consistentes (mismo gesto, misma postura inicial) y más episodios.

### El robot hace cosas raras al empezar
- **Causa:** ACT queda fuera de lo que conoce si arranca en una postura distinta de la de las grabaciones.
- **Solución:** llevar el brazo a la postura de inicio del entrenamiento antes de soltar el modelo.

## Cámaras

### Fotogramas negros o con franjas
- **Causa:** las dos cámaras compartían un hub USB 2.0 (480 Mb/s) con el receptor del ratón. Estas cámaras reservan mucho ancho de banda aunque vayan en MJPG.
- **Solución:** cada cámara directa a un puerto del portátil. Mientras estaban en el hub, MJPG en vez de YUYV ayudaba algo.

### Cámaras intercambiadas tras reconectar
- **Causa:** `/dev/videoN` depende del orden en que Linux detecta las cámaras, y las dos son el mismo modelo. Si se cruzan no da ningún error: el modelo recibe la vista equivocada y se comporta mal.
- **Solución:** identificarlas por puerto con `/dev/v4l/by-path/...-usb-0:<puerto>:1.0-video-index0` (resuelto con `readlink -f`). Si una cámara no está en su puerto, falla al abrir en vez de cruzarse.

### `Failed to open OpenCVCamera`
- **Causa:** otro programa tiene la cámara abierta (la app web con la vista en vivo).
- **Solución:** cerrar la app antes de grabar o probar. Para ver quién la usa: `fuser -v /dev/video*`.

### Colores raros, robot errático (hackathon)
- **Causa:** unos datasets se grabaron en BGR y otros en RGB; si la ejecución no coincide con el entrenamiento, el modelo «ve» otros colores.
- **Solución:** comprobar el orden de color de cada dataset y usar el mismo al ejecutar.

## Entrenamiento local

### La 4090 de portátil entrena lenta y la estimación salta entre 1 h 30 y 5 h
- **Causa:** la gráfica estaba limitada a **40 W** (una 4090 de portátil está pensada para 80-175 W). Que la estimación salte indica pasos irregulares.
- **Qué revisar:** cargador original enchufado, modo de energía en Rendimiento (`powerprofilesctl set performance`), servicio `nvidia-powerd` activo (Dynamic Boost) y modo silencioso del fabricante. Ver el límite con `nvidia-smi -q -d POWER`.

### Al pegar un comando largo, la terminal entra en «modo multilínea»
- **Causa:** ble.sh (sugerencias del historial) pasa a edición multilínea si el texto pegado lleva un salto de línea; Enter ya no ejecuta.
- **Solución:** Ctrl+J para ejecutar, o poner el comando en un script y lanzarlo con `bash script.sh`.

### Claude Code no deja hacer scroll sin ratón
- **Causa:** `"tui": "fullscreen"` en `~/.claude/settings.json`: Claude Code gestiona su propio scroll y no usa el historial de la terminal.
- **Solución:** quitar esa opción. Después funcionan el touchpad y Shift+RePág.

## Entrenamiento en Hugging Face Jobs

- **`-c` desaparece del comando:** sin `--` antes de `bash -c`, el CLI de `hf jobs run` se queda con `-c`. Usar `hf jobs run ... python:3.12 -- bash -c "..."`.
- **No arranca con muchos procesos de carga:** `num_workers` por encima de ~32 falla.
- **Lote:** 8-16. Lotes enormes (64) no aportan y el cuello de botella es cargar los vídeos de dos cámaras.
- **Token:** usar el token local (`~/.cache/huggingface/token`) como secreto del trabajo.
- **Extras de pip:** `lerobot[dataset,training]`.
- **Trackio:** pide cuenta PRO (error 402), así que se quitan las opciones `--trackio.*`.

## Hardware y sistema

### El maestro responde `{}` (sin motores)
- **Causa:** los servos se quedan colgados.
- **Solución:** desenchufar la alimentación del maestro 5-10 s y volver a enchufar.

### Servo de repuesto: faltan motores en el bus
- **Causa:** el repuesto trae el ID de otro motor y choca con él.
- **Solución:** `setup_motor` con solo ese motor conectado. Luego calibración «híbrida»: mantener los valores de los demás motores y calibrar solo el nuevo, porque recalibrar entero desplaza todas las articulaciones respecto al entrenamiento.

### Instalación de VS Code colgada
- **Causa:** el paquete `.deb` pregunta (debconf) si añadir el repositorio de Microsoft, y sin terminal se queda esperando para siempre.
- **Solución:** matar el proceso que pregunta y ejecutar `DEBIAN_FRONTEND=noninteractive dpkg --configure -a`.
