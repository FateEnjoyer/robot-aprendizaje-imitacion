# Bitácora

## 18-nov-2026 · Preparación
- Entorno en Windows + WSL: Miniforge, entorno conda `lerobot` (LeRobot 0.7.0, Python 3.12), CUDA de la RTX 4060 visible desde WSL.
- Brazos conectados a WSL con `usbipd` (cada reconexión: `detach` + `attach`).

## 20-22-nov-2026 · Physical AI Hackathon (Bilbao)
- Robot móvil **LeKiwi** (brazo SO-101 + base con ruedas + Raspberry Pi 5) teleoperado desde un SO-101 maestro.
- Red portátil ↔ Pi por cable con Conexión compartida de Windows y WSL en modo *mirrored*.
- **21-nov: primer ciclo completo** grabar → entrenar → ejecutar: con solo 3 episodios, el robot fue solo a por el bloque.
- 22-nov: datasets de tareas de cocina (huevos, ensalada, 30-50 episodios). La integración quedó resuelta (colores, calibración, 30 Hz, postura inicial, cámaras), pero **los modelos no aprendían la tarea**: pocas demostraciones y poco consistentes.
- Lección principal: la calidad y consistencia de las demostraciones pesa más que cualquier ajuste.

## 9-dic-2026 · Paso a Ubuntu y dos SO-101 fijos
- Se pasa de Windows + WSL a Ubuntu 24.04 nativo (las cámaras USB funcionan sin trucos). Se recuperan scripts y calibraciones.
- Se abandona el LeKiwi: montaje con **dos SO-101 fijos** (maestro + seguidor) sobre un tapete con recuadros.
- Recalibración de los dos brazos y cámaras pinza + arriba.
- **Grabados 40 episodios** de «coge el bloque rojo y déjalo en el recuadro rojo» (20 s cada uno, reset manual con la flecha derecha, avisos en pantalla).
- Dataset subido a Hugging Face. Varios intentos de entrenamiento en HF Jobs (ver problemas); el que termina: **ACT, 20 000 pasos, lote 8, ~18 min** (16 de entrenamiento; una H200).
- App web propia (`robot_app`): cámaras en vivo, ajustes y botones de grabar/practicar.

## 10-dic-2026 · Primer modelo funcionando
- Descargado el modelo final y probado con `lerobot-rollout`: **completa la tarea**, pero se mueve a tirones.
- Tirones resueltos sin reentrenar: interpolación ×2 + *temporal ensembling* de ACT (recalcula en cada paso y promedia).
- Quedaba un tembleque al acercarse al cubo. La causa principal eran fotogramas negros o con franjas de las cámaras por compartir un hub USB 2.0. Conectadas directamente al portátil, **el robot va «súper bien»**.
- Las cámaras pasan a identificarse por puerto USB (se habían intercambiado al cambiarlas de puerto).
- Grabado el vídeo de demostración (`docs/media/demo_cubo_rojo.mp4`): ciclo completo, de coger el bloque a dejarlo en el recuadro.
- **Siguiente fase decidida:** varios cubos de colores y elegir por orden de texto. ACT no lee la orden, así que se pasa a un modelo VLA. Comparados SmolVLA, pi0 y pi0.5 con su documentación: se elige **SmolVLA**, que se puede afinar y ejecutar con el material disponible y está preentrenado con brazos SO-100. pi0.5 queda para más adelante. Detalles en [smolvla.md](smolvla.md).
- Propuesto en las prácticas: probar SmolVLA con el dataset del cubo rojo antes de grabar colores (experimento 1).
- Instalado el extra `lerobot[smolvla]==0.7.0` (0.7.0 es la última versión publicada).
- **Prueba de SmolVLA en la RTX 4060** (100 pasos, lote 8): sin errores, 3,5 GB de memoria máxima de 8, 0,31 s por paso, la pérdida baja de 0,54 a 0,25. Entrena 100 M de los 450 M de parámetros (el experto de acciones). Estimación para 20.000 pasos con lote 16: unas 3 h 30 min.
- **Entrenamiento real de SmolVLA lanzado en otro portátil con una RTX 4090** (LeRobot 0.7.1 desde GitHub; lote 16, 20.000 pasos, una copia cada 5.000).
- Medición informal de ACT: coge bien el bloque en el centro del recuadro y **le cuesta en los extremos**, que tienen pocas demostraciones. Para mejorarlo, grabar episodios en los extremos; en el dataset de colores, repartir posiciones por todo el recuadro.
- **Hoja de ruta** con dos rutas: clásica (visión + calibración + cinemática inversa) y aprendizaje (ACT → VLA). Ver [hoja_de_ruta.md](hoja_de_ruta.md).
- **A1 empezada:** detector de cubos por color con OpenCV (`scripts/vision/detectar_cubos.py`) en la cámara de arriba. Detecta rojo, amarillo, verde, azul y morado. Azul y morado se separan bien por tono (H ≈ 99 frente a ≈ 121). Problemas: la cámara de arriba **sobreexpone** la cara superior (el amarillo sale casi blanco), así que hay que fijar la exposición manual; y cubos que se tocan se recortan entre sí.
- El tapete tiene un recuadro de color en cada esquina: objetivo natural, «cada cubo a su recuadro».

![Detección de cubos](media/a1_deteccion_cubos.jpg) ![Azul frente a morado](media/a1_azul_morado.jpg)
- **Exposición de la cámara de arriba para visión:** barrido de valores manuales; con **30** no hay caras quemadas y se detectan los 5 colores enteros. ⚠️ Solo para la ruta clásica: ACT y SmolVLA se entrenaron con esa cámara en **automático**, y la exposición manual se queda puesta al cerrar el programa. El visor (`scripts/vision/ver_deteccion.py`, en vivo en el navegador) la devuelve a automático al salir.

![Detección con exposición 30](media/a1_exposicion_30.jpg)
- **A2, primera parte: de píxeles a centímetros del tapete.** Tapete pegado a la mesa. Se detectan las 4 esquinas del recuadro blanco central (ajustando una recta a cada lado e intersectándolas) y, con su medida real (**16 × 10,5 cm**), se calcula la homografía. Las 4 zonas de depósito quedan guardadas en cm en `calibracion/tapete.json` (salen simétricas, lo que confirma la calibración). La segunda parte (tapete → robot) va con la A3.

![Recuadro central](media/a2_recuadro_central.jpg) ![Zonas de depósito](media/a2_zonas_deposito.jpg)
- **Zonas de depósito corregidas:** la primera versión salía desplazada (caja recta sobre una imagen en perspectiva, y las rayas azul oscuro casi invisibles). Nuevo método: **vista cenital** (se «endereza» la imagen con la homografía, de modo que los recuadros quedan cuadrados) + búsqueda de un contorno de cuadrado de 5,0 × 4,8 cm. Amarillo, rojo y verde detectados; azul por simetría (coincide con lo que se ve en la vista cenital).
- **A3 empezada, cinemática directa:** instalado `placo` (`lerobot[placo-dep]==0.7.0`) y URDF oficial del SO-101 (TheRobotStudio/SO-ARM100, «new calib»). `scripts/cinematica/ver_punta.py`: teleoperando, muestra dónde está la punta del seguidor en cm. Tocando 4 esquinas del recuadro central: **ángulo recto perfecto (90,2°) y mesa a Z ≈ −1 cm**, pero las distancias salen **~14 % más pequeñas** que con la regla. Datos en `calibracion/puntos_robot_10dic.md`.
- Comprobación con una «regla de cubos» (4 × 2,5 cm) vista por la cámara: **la medida del recuadro con la regla es correcta y el error de distancias está en el modelo del brazo**.
- Ajuste por mínimos cuadrados con los 4 puntos: la posición del tapete respecto al robot queda con **~1,3 cm de error medio** (esquina superior izquierda del recuadro a ~39,6 cm de la base). Con 4 puntos no se puede saber qué articulación está desfasada. Siguiente: 8-10 puntos con la pinza vertical y a distintas alturas.
- Alcance: las esquinas lejanas del recuadro (~39 cm) **no se alcanzan con la pinza vertical**; habrá que limitar la zona de trabajo o acercar el robot.
- **Calibración robot ↔ tapete con 8 puntos** (esquinas, cruz, encima de un cubo, centros de 3 zonas): con un desfase de −7,3° en el codo, **error medio 2,7 mm y máximo 7,4 mm**. Suficiente para coger un cubo de 2,5 cm. Guardado en `calibracion/robot_tapete.json`. Validado con la zona azul, que no entró en el ajuste: **3 mm de error**. Siguiente: cinemática inversa, que el brazo vaya solo a un punto del tapete.

## 11-dic-2026 · Experimento 1 de SmolVLA

- Modelo traído del portátil de la 4090; entrenado con LeRobot 0.7.1, carga sin cambios en 0.7.0.
- Cubo rojo: lo hace bien, con tirones entre tramos (mejoran con `--inference.type=rtc`). Cubo azul solo: lo coge. **Los dos cubos a la vez con la orden «azul»: se queda en medio y no coge nada.** Confirma que hace falta el dataset de colores. Detalles en [smolvla.md](smolvla.md).

## 11-dic-2026 · Dataset de colores y entrenamiento de SmolVLA

- **Guía de colocación** (`scripts/vision/guia_cubos.py`): sortea una disposición de los 4 cubos y la dibuja sobre la cámara de arriba en el navegador; marca cada cubo cuando está en su sitio. Se integra en la grabación (`scripts/grabar_colores.sh <color> [N]`): en cada reset sortea una disposición nueva. El detector (`detectar_cubos.py`) gana filtros de tamaño, forma (casi cuadrada) y macizo, porque el brazo naranja salía como un cubo «rojo».
- **Dataset `so101_colores`: 100 episodios**, 25 por color (rojo, azul, verde, amarillo), los 4 cubos siempre en la mesa en posiciones al azar. Orden: «Pick up the {color} cube and place it in the {color} square». 37.011 fotogramas a 30 fps.
- **Revisión de los 100:** primer y último fotograma de cada uno (el cubo pedido acaba en su recuadro en todos) y comprobación numérica (sin huecos de tiempo ni saltos, la pinza abre y cierra en todos). Solo un detalle: en el episodio 16 la cámara de la pinza cambia de color un instante (balance de blancos automático). Se deja.
- El amarillo sale pálido en la cámara de arriba (exposición automática). Se deja así: es el único cubo de ese color y el dataset entero está grabado con esa exposición. Si al probar falla con el amarillo, se fija la exposición y se regraba todo.
- **Entrenamiento en el portátil de la 4090** (`scripts/entrenamiento/entrenar_smolvla_colores.sh`): lote 32, 30.000 pasos, copia cada 5.000, aumento de imagen **sin saturación ni tono** (brillo, contraste, nitidez y giro/desplazamiento pequeños), VLM congelado. Ajustes revisados contra la documentación oficial, el artículo de SmolVLA y fine-tunes de la comunidad. Dataset pasado por la wifi, sin Hugging Face. 1,68 pasos/s con la gráfica al 100 %: unas 5 h.
- **Plan de prueba:** copias de 10.000 a 30.000 pasos (pasarse de pasos puede hacer que memorice; ver pi0.5 más abajo), disposiciones nuevas de la guía; apuntar por separado «coge un cubo» y «coge el del color pedido». Si falla al elegir color, segundo entrenamiento con la visión descongelada (`--policy.train_expert_only=false --policy.freeze_vision_encoder=false`: con `train_expert_only=true`, el valor por defecto, se congela todo el VLM aunque se pida lo otro).
- **pi0.5 en el GX10** (ASUS Ascent GX10, GB10, 128 GB, ARM; `scripts/entrenamiento/entrenar_pi05_gx10.sh`): entorno aparte, dataset y tokenizer por la wifi, sin cuenta de Hugging Face en ese equipo. Fine-tune completo en bf16, lote 32, **8.000 pasos**, copia cada 2.000, mismo aumento de imagen que SmolVLA. ~46 h. Problemas y decisiones en [problemas.md](problemas.md#pi05-en-el-gx10-arm-gb10).
- **Prueba de modelos:** `probar_smolvla.sh` acepta un color (`red`, `blue`…) y convierte en la frase exacta del dataset; al parar pregunta si cogió un cubo y si era el pedido, y lo apunta en `~/resultados_smolvla.csv`.
- **A3, cinemática inversa** (`scripts/cinematica/ir_a_punto.py`): el IK de LeRobot exige la orientación completa y la muñeca topa en 95°, así que se resuelve por mínimos cuadrados con la posición como prioridad y la inclinación como penalización. Error del cálculo < 1 mm. Alcance real a 3 cm de la mesa: zonas cercanas (~31 cm) con la pinza casi vertical (7-10°), cruz y zonas lejanas (~36-38 cm) inclinada 21-30°, esquinas lejanas (~42 cm) 45°: hay que limitar la zona de trabajo a la mitad cercana o acercar el robot.
- **Demo de la calibración** (`scripts/cinematica/demo_calibracion.py`): teleoperando, la cámara de arriba marca los cubos en cm y un punto donde el robot calcula que está su pinza; si la calibración es buena, el punto va pegado a la pinza real.
- **Prueba en el robot:** a 8 cm sobre las zonas azul y amarilla. Amarilla centrada; azul desviada ~5 mm hacia el borde. Dentro del error de la calibración (2,7 mm de media, 7,4 de máximo): no se toca. Preparada la bajada vertical hasta 1,5 cm con la pinza abierta (`--bajar=1.5`), sin probar aún.
- **Revisión del repo** (3 revisores: documentación, scripts, cinemática). Arreglado: en `ir_a_punto.py`, la muñeca ahora va a 0° (con giro la punta se desvía ~3 mm), al salir o con Ctrl+C sube en vertical por los puntos ya recorridos, un segundo Ctrl+C en la vuelta lo deja quieto y con fuerza, y no arranca si el primer tramo baja de donde está; en la app, una carrera que podía reabrir las cámaras al empezar a grabar; en los entrenamientos, un fallo de `lerobot-train` ya no pasa desapercibido. Segunda vuelta de revisión: **LeRobot suelta el brazo al desconectar, también al cerrarse Python por un error**, así que «parar a medias» lo dejaba caer; ahora la fuerza solo se quita en la postura de partida (`disable_torque_on_disconnect=False`), y si se para a medias o hay un error de comunicación se queda quieto y con fuerza. Además: límite de 35° de inclinación abajo (las esquinas lejanas se rechazan), la bajada sigue la misma solución del cálculo punto a punto, y una opción mal escrita (`--simulr`) ya no mueve el robot. Dedos: con `--bajar=1.5` la mandíbula fija queda a ~0,8 cm de la mesa (mallas del URDF). Nueva prueba con robot falso (`prueba_ir_a_punto.py`, retirada después al aparcar la ruta A: 26 casos de corte y error, comprobada estropeando el script a propósito de 9 formas) y **revisión diaria** (`scripts/revisar.sh`, se lanza a mano al cerrar el día; comprueba lo automático, el resto se repasa a mano).

## 11-dic-2026 · Primer agarre con la ruta clásica
- Bajada a la zona azul: el dedo fijo quedó encima del cubo. La «punta» del URDF es el dedo fijo y el modelo 3D se equivocó dos veces con hacia dónde abre el móvil.
- Solución práctica: postura de agarre grabada a mano (pinza cerrada sobre el cubo con el maestro, `ver_punta.py`); el script baja en vertical y acaba en esa postura, más 5 mm de ajuste porque movido por el programa el brazo cede distinto.
- **Coge el cubo de la zona azul, lo sube a 8 cm y lo vuelve a dejar** (`python ir_a_punto.py azul --bajar=1.5`).
- Duda abierta: con posturas grabadas la ruta A solo vale donde se ha grabado una; su ventaja («esté donde esté») depende de que el cálculo acierte solo.


## 14-dic-2026 · SmolVLA de colores: sabe dónde dejar, no cuál coger

- Modelo de 30.000 pasos en el robot: deja los cubos en el recuadro pedido, pero **falla el color del cubo casi siempre** (~90 %, a ojo). A veces baja entre dos cubos, donde no hay nada, y si falla un agarre no se recupera.
- **Prueba sin robot** con las imágenes de 89 de las 100 grabaciones: se pide cada color y se mira hacia dónde arranca la base. Con el color que se grabó, va al cubo pedido (correlación 0,81; la persona, 0,91). Con otro color sobre la misma imagen, **no va al cubo pedido (0,10)**.
- **Lectura:** ha memorizado «esta disposición → este movimiento» en vez de «este color → este cubo». Causa probable: cada disposición se grabó con un solo color, así que la imagen bastaba para acertar al entrenar. El recuadro sí lo aprende porque está siempre en el mismo sitio.
- **No son los pasos:** la misma prueba en las copias de 5.000, 10.000, 15.000, 20.000 y 25.000 da entre 0,02 y 0,11 con el color cambiado. Quedan el dataset y la visión congelada; pi0.5 (mismos datos, nada congelado) ayuda a separarlos. Prueba: `scripts/prueba_color.py`.
- **pi0.5 (8.000 pasos, GX10), misma prueba: 0,85 con el color grabado y 0,91 con el color cambiado.** Sí va al cubo que se le pide, con los mismos datos: el dataset basta para aprender los colores y el límite está en SmolVLA tal como se entrenó (modelo más pequeño y visión congelada; sin separar cuál de las dos). Falta verlo en el robot.

| Modelo | Color grabado | Color cambiado |
|---|---|---|
| SmolVLA, 30.000 pasos | 0,81 | 0,10 |
| pi0.5, 8.000 pasos | 0,85 | **0,91** |

- **pi0.5 en el robot: coge el color pedido y lo deja en su recuadro, 11 de 11 pruebas apuntadas** (azul 5, rojo 2, amarillo 2, verde 2). El modelo corre en el GX10 y el portátil manda imágenes y mueve el brazo, unidos por cable directo: 0,22 s por respuesta (cada una cubre 1,7 s de movimiento).
- Antes hubo 2 pruebas por wifi y con las cámaras en orden equivocado en el servidor, sin contar en esas 11 (ver [problemas](problemas.md)). Corregido el orden, la prueba sin robot a través de la red pasa de 0,67 a 0,84.
- **Panel de órdenes** (`bash ~/probar_pi05.sh panel`): página con un botón por color y una casilla de texto; el modelo y el brazo se quedan conectados y no hay que relanzar nada. Usa el modo `--interactive` de LeRobot. Entre una orden y otra el brazo vuelve a reposo, de donde salen todas las grabaciones. Ensayado con el modelo real y un brazo simulado; falta en el robot.
- Publicados en Hugging Face: modelo [`pi05_so101_colores`](https://huggingface.co/Panchesco4/pi05_so101_colores) y dataset [`so101_colores`](https://huggingface.co/datasets/Panchesco4/so101_colores).
- **Vídeo de una de las pruebas:** orden «green» con los cuatro cubos juntos; coge el verde, lo deja en su recuadro y vuelve a reposo.

![pi0.5 coge el cubo verde entre cuatro](media/demo_colores_verde.gif)

- **Versión portátil en un repositorio aparte:** [`so101-pi05-cubos-por-color`](https://github.com/FateEnjoyer/so101-pi05-cubos-por-color) (privado por ahora). Todo en un solo ordenador, sin GX10 ni red: `iniciar.sh` comprueba brazo, calibración, cámaras y modelo, y abre el panel, que enseña qué está conectado. Las cámaras se asignan una vez con un asistente, porque las dos tienen el mismo número de serie y solo se distinguen por el puerto.
- Ensayada con el modelo real y un brazo simulado: no se mueve hasta recibir una orden, se mueve con ella y vuelve a reposo al cerrar. **Falta con el brazo y las cámaras de verdad, en un ordenador con gráfica de 12 GB o más** (la RTX 4060 no llega).

## 15-dic-2026 · Secuencias de colores en el panel

- En [`so101-pi05-cubos-por-color`](https://github.com/FateEnjoyer/so101-pi05-cubos-por-color): escribes «rojo, azul y verde» y los hace en ese orden, volviendo a reposo entre uno y otro.
- **Sin tiempo fijo por cubo:** con un límite de tiempo, un segundo intento de agarre que iba bien se cortaría y el cubo quedaría a medias. El panel pasa al siguiente cuando ve, por el brazo, que ha dejado el anterior.
- **Cómo lo ve:** LeRobot 0.7.0 no avisa al terminar, así que el panel lee hombro, codo y pinza. Da el cubo por dejado cuando el brazo se ha alejado de reposo, ha tenido la pinza agarrando (entre 5 y 17) 1 s seguido y ha vuelto cerca de reposo con la pinza cerrada. Un agarre fallido cierra la pinza del todo y no cuenta.
- **Umbrales sacados de las 100 grabaciones:** pasándolas por el panel, detecta el final en 93, siempre en los últimos 2,6 s y nunca antes de soltar. Las otras 7 se cortaron antes de volver a reposo.
- Ensayado con un simulacro que reproduce grabaciones en lugar del brazo: hace la secuencia entera y cambia de cubo solo. **Falta en el robot.**
- **Órdenes por voz:** botón Hablar en el panel. Vosk pasa la voz a texto en el propio ordenador, sin internet, y solo elige entre los colores y unas pocas palabras, así que casi no se equivoca. Funciona con el simulacro y el micrófono del portátil. Parar sigue solo en el botón.
