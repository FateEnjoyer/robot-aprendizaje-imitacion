# Problemas y soluciones

Formato: **síntoma** → causa → solución.

## Movimiento y modelo

### El robot hace la tarea pero a tirones cada ~3 s
- **Causa:** ACT predice un tramo de 100 acciones (`chunk_size`) y, por defecto, lo ejecuta entero (`n_action_steps: 100`) antes de volver a mirar. Al pasar de un tramo a otro hay un salto y una pausa mientras calcula.
- **Solución (sin reentrenar):** en `lerobot-rollout`
  ```
  --interpolation_multiplier=2 --policy.n_action_steps=1 --policy.temporal_ensemble_coeff=0.005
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
- **Causa:** la gráfica bajaba a **~40 W** (una 4090 de portátil está pensada para 80-175 W). No era el límite configurado (115 W, ver abajo). Que la estimación salte indica pasos irregulares.
- **Qué revisar:** cargador original enchufado, modo de energía en Rendimiento (`powerprofilesctl set performance`), servicio `nvidia-powerd` activo (Dynamic Boost) y modo silencioso del fabricante. Ver el límite con `nvidia-smi -q -d POWER`.
- **11-dic:** el límite era 115 W (máx. 130 W) y, entrenando el dataset de colores (lote 32), la gráfica va al 100 % y a 114 W: **1,68 pasos/s**, unas 5 h para 30.000 pasos. De vez en cuando baja de golpe a ~40 W (causa por confirmar: carga de datos o temperatura).

## Entrenamiento en Hugging Face Jobs

- **`-c` desaparece del comando:** sin `--` antes de `bash -c`, el CLI de `hf jobs run` se queda con `-c`. Usar `hf jobs run ... python:3.12 -- bash -c "..."`.
- **No arranca con muchos procesos de carga:** `num_workers` por encima de ~32 falla.
- **Lote:** 8-16. Lotes enormes (64) no aportan y el cuello de botella es cargar los vídeos de dos cámaras.
- **Token:** usar el token local (`~/.cache/huggingface/token`) como secreto del trabajo.
- **Extras de pip:** `lerobot[dataset,training]`.
- **Trackio:** pide cuenta PRO (error 402), así que se quitan las opciones `--trackio.*`.

## pi0.5 en el GX10 (ARM, GB10)

- **Tokenizer con licencia:** pi0.5 usa el de PaliGemma (`google/paligemma-3b-pt-224`), que pide aceptar la licencia de Google y una cuenta. Se descarga una vez en otro equipo y se copian sus 4 archivos. `--policy.text_tokenizer_name` **no basta**: el preprocesador guardado en `pi05_base` trae el nombre de Google y manda él. Solución: copia local de `pi05_base` (pesos enlazados) con ese nombre cambiado en los `.json`.
- **LeRobot 0.7 separa extras:** con solo `lerobot[pi]` falla al importar `datasets`. Hace falta `lerobot[pi,training]`.
- **PyTorch para el GB10:** ruedas cu130 para aarch64 (`--index-url https://download.pytorch.org/whl/cu130`), instaladas antes que LeRobot.
- **El aumento de nitidez falla en el procesador ARM** (`Xbyak … label is too far` en `conv2d`). Solución: hacer el aumento en la gráfica (`--dataset.image_transforms.backend=gpu --dataset.image_transforms.gpu_compile=false`).
- **Velocidad:** fine-tune completo, bf16, lote 32: **20,5 s/paso** con la gráfica al 96 % y 48 GB de memoria. No hay cuello de botella: es lo que da el chip. 30.000 pasos serían ~170 h.
- **Cuántos pasos:** casos publicados de pi0.5 con SO-101 rinden mejor hacia 1.600-2.500 muestras por episodio y empeoran (memorizan) por encima de ~4.000. Para 100 episodios y lote 32: **5.000-8.000 pasos**. Lo mismo puede aplicar a SmolVLA a 30.000 pasos (9.600 muestras por episodio): probar también sus copias intermedias.

### Servirlo por red (`lerobot-policy-server`)
- **`Canonical feature names must exactly match policy input_features`:** pi0.5 se entrenó con una tercera cámara vacía y el servidor exige recibirla. Solución: servir una copia del `config.json` sin ella (`scripts/servidor_pi05.sh`); estaba enmascarada, no influye.
- **Acierta menos por red (0,67 en vez de 0,91):** pi0.5 distingue las cámaras por su **posición** en `input_features`, no por su nombre. Al escribir esa copia se cambió el orden; el del entrenamiento es el del dataset (pinza, arriba). No da ningún error. Con el orden original: 0,84.
- **`Remote inference request deadline exceeded`:** por wifi, las imágenes sin comprimir tardaban más de 5 s. Con `--inference.encoding=jpeg`, 0,3 s; por cable directo y sin comprimir, 0,22 s y sin picos. Comprimir no empeoró el acierto.

### pi0.5 en el mismo ordenador que el brazo
Encontrado leyendo el código de LeRobot 0.7.0 y con un brazo simulado, antes de probarlo en el robot.
- **`--inference.type=rtc` con `rtc.enabled=false` haría retroceder el brazo:** pide el bloque siguiente cuando quedan 30 acciones y lo añade detrás sin recortar, así que repite cerca de 1 s de movimiento en cada cambio. Solución: `--inference.type=sync` (ejecuta 50 pasos, vuelve a mirar y calcula).
- **Si una cámara se suelta en marcha, el brazo puede caer:** para volver a reposo LeRobot necesita leer las cámaras; si no puede, le quita la fuerza donde esté.
- **Si la calibración de los motores no coincide con el archivo, el panel se queda en «Conectando…»:** LeRobot pregunta por la terminal y la pregunta no se ve. Solución: comprobarla antes de lanzar.

## Cinemática (A3)

### Al bajar a coger, un dedo queda encima del cubo
- **Causa:** la pinza del SO-101 tiene un dedo **fijo** y uno **móvil**, y el punto de referencia del URDF (`gripper_frame_link`) está en el dedo fijo. Apuntar ese punto al centro del cubo pone el dedo fijo encima y el móvil se abre hacia un lado.
- **Solución:** postura de agarre **grabada a mano**: con el maestro se cerró la pinza sobre un cubo centrado en la zona azul y se leyó la postura (`ver_punta.py`). `ir_a_punto.py --bajar` baja en vertical y acaba en esa postura, más un ajuste de 5 mm (movido por el programa, el brazo cede distinto que llevado con el maestro). En zonas sin postura grabada se niega a bajar.
- **Ojo:** el modelo 3D (URDF) daba otra dirección de apertura de los dedos; dos intentos calculando el desplazamiento dejaron el cubo fuera. En la pinza manda la medida real.

## Hardware y sistema

### El maestro responde `{}` (sin motores)
- **Causa:** los servos se quedan colgados.
- **Solución:** desenchufar la alimentación del maestro 5-10 s y volver a enchufar.

### Servo de repuesto: faltan motores en el bus
- **Causa:** el repuesto trae el ID de otro motor y choca con él.
- **Solución:** `setup_motor` con solo ese motor conectado. Luego calibración «híbrida»: mantener los valores de los demás motores y calibrar solo el nuevo, porque recalibrar entero desplaza todas las articulaciones respecto al entrenamiento.
