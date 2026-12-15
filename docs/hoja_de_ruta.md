# Hoja de ruta

**Objetivo final:** varios cubos de colores en la mesa; se le dice al robot «coge el azul» y lo coge **esté donde esté**, y lo deja en el recuadro.

Se avanza por **dos rutas en paralelo**, para aprender las dos formas de hacerlo y compararlas:

- **Ruta A, clásica:** visión artificial + calibración + cinemática inversa. Sin demostraciones; funciona en cualquier posición. Es lo que usa hoy la industria.
- **Ruta B, aprendizaje por imitación:** el robot aprende de demostraciones (ACT y después un VLA). Es lo más nuevo en IA para robots.

Cada etapa tiene un **hito**: una prueba concreta que dice que está terminada.

```mermaid
flowchart TD
    E0["✅ Etapa 0 · Montaje<br/>2 SO-101, cámaras, calibración"]
    B1["✅ B1 · ACT: un cubo, una tarea<br/>coge el bloque rojo"]
    B2["✅ B2 · SmolVLA con el dataset rojo<br/>experimento de 3 pruebas"]
    B3["✅ B3 · Dataset de colores<br/>todos los cubos, órdenes en inglés"]
    B4["🔄 B4 · Modelo VLA de colores<br/>obedece la orden"]
    A1["✅ A1 · Detectar cubos<br/>color y posición en la imagen"]
    A2["✅ A2 · Calibrar cámara y mesa<br/>píxel → cm"]
    A3["✅ A3 · Cinemática inversa<br/>la pinza toca un punto X,Y"]
    A4["🔄 A4 · Coger y dejar<br/>secuencia completa"]
    A5["⬜ A5 · Órdenes por color"]
    C["⬜ C · Comparar A frente a B<br/>mismos cubos, mismas pruebas"]
    D["⬜ D · Combinar<br/>la visión localiza, la IA agarra"]
    P["🔄 P · Panel de órdenes<br/>escribes la orden y la cumple"]

    E0 --> B1 --> B2 --> B3 --> B4 --> C
    E0 --> A1 --> A2 --> A3 --> A4 --> A5 --> C
    C --> D
    C --> P
```

## Etapa 0 · Montaje ✅
- Dos SO-101 (maestro y seguidor) calibrados, cámaras de pinza y de arriba identificadas por puerto USB, LeRobot 0.7.0 en Ubuntu.
- **Hito:** teleoperar viendo las dos cámaras sin cortes. *Cumplido el 10-dic, tras quitar el hub USB.*

## Ruta B: aprendizaje por imitación

### B1 · ACT: un cubo, una tarea ✅
- 40 demostraciones del bloque rojo, ACT entrenado y movimiento suavizado.
- **Hito:** coge el bloque y lo deja en el recuadro de forma autónoma. *Cumplido el 10-dic (vídeo en el README).*
- **Medición:** bien en el centro del recuadro; falla en los extremos, por falta de demostraciones ahí.

### B2 · SmolVLA con el dataset rojo ✅
- Afinar SmolVLA con las mismas 40 demostraciones ([smolvla.md](smolvla.md)).
- **Hito:** las 3 pruebas del experimento: (1) solo rojo; (2) solo azul con la orden «azul»; (3) rojo y azul con la orden «azul».
- *Cumplido el 11-dic:* (1) y (2) bien; (3) se queda entre los dos cubos. Confirma que hace falta el dataset de colores ([smolvla.md](smolvla.md)).

### B3 · Dataset de colores ✅
- Plan acordado: **4 cubos (rojo, azul, verde y amarillo) en la mesa en cada episodio**, **25 episodios por color** (unos 100), cada cubo a su recuadro y posiciones cambiadas en cada episodio (extremos incluidos). Se graba por tandas, una por color, en un mismo dataset, y se entrena todo junto. Si falla en un color o una zona, se graban más solo de eso.
- Órdenes **en inglés** (el modelo se preentrenó en inglés): «Pick up the <color> cube and place it in the <color> square» (red, blue, green, yellow).
- **Hito:** unos 100 episodios grabados y revisados. *Cumplido el 11-dic: 100 episodios, revisados uno a uno.*

### B4 · Modelo VLA de colores 🔄
- **Hito:** con la misma mesa y órdenes distintas, coge el cubo pedido (medido sobre 10 pruebas por color).
- 11-dic: SmolVLA entrenando en la RTX 4090 y **pi0.5 en paralelo** en el GX10, con el mismo dataset, para compararlos.
- 14-dic: SmolVLA deja bien pero no distingue qué cubo coger; pi0.5 sí (prueba sin robot, ver [bitácora](bitacora.md)). pi0.5 no cabe en la RTX 4060: se sirve desde el GX10 (`scripts/servidor_pi05.yaml`) y el portátil mueve el brazo (`scripts/probar_pi05.sh`). **En el robot: 11 de 11** (azul 5, rojo 2, amarillo 2, verde 2). [Vídeo](media/demo_colores_verde.mp4). Para cerrar el hito faltan pruebas hasta 10 por color.

## Ruta A: clásica

### A1 · Detectar cubos ✅
- OpenCV: filtrar por color (HSV) en la cámara de arriba → centro y orientación de cada cubo. Más adelante, YOLO para objetos que no se distinguen por color.
- **Hito:** en pantalla, cada cubo marcado con su color, su centro y su ángulo. *Cumplido el 10-dic: 5 colores (rojo, amarillo, verde, azul y morado) en vivo, con exposición 30.*

### A2 · Calibrar cámara y mesa ✅
- Llevar la pinza a 4-6 puntos del tapete, marcarlos en la imagen y calcular la homografía (`cv2.findHomography`).
- **Hito:** se pincha en la imagen y se obtiene la posición real en la mesa, en coordenadas del robot, con unos pocos mm de error.
- *10-dic:* píxel → cm del tapete (`calibracion/tapete.json`, zonas de depósito incluidas) y tapete → robot con 8 puntos (`calibracion/robot_tapete.json`, 2,7 mm de error medio).
- Ojo: la homografía vale para el **plano de la mesa**. La cara de arriba de un cubo está unos cm más alta y la cámara la ve desplazada (paralaje); hay que corregirlo con la altura del cubo.

### A3 · Cinemática inversa ✅
- Modelo 3D (URDF) fuera del repo: `git clone https://github.com/TheRobotStudio/SO-ARM100 ~/so101_urdf_src/repo` (se usa `Simulation/SO101/so101_new_calib.urdf`).
- URDF del SO-101 con el desfase del codo de la calibración. El IK de LeRobot (`placo`) exige la orientación completa y no sirve aquí; solver propio por mínimos cuadrados (`scripts/cinematica/ir_a_punto.py`).
- **Hito:** se le da un punto X, Y y la punta de la pinza lo toca.
- Para coger, el modelo 3D falla con los dedos (la «punta» es el dedo fijo y la apertura real no coincide): en la zona azul se usa una postura de agarre grabada a mano con el maestro, más un ajuste de 5 mm.

### A4 · Coger y dejar 🔄
- **Aparcada (11-dic):** hace la misma tarea que la ruta B. Se retoma solo si el modelo entrenado falla con cubos fuera de las posiciones de las demostraciones; si no, queda como comparación (C).
- 11-dic: en la zona azul baja, cierra, sube el cubo y lo vuelve a dejar ✅. Falta llevarlo a otro recuadro y que valga fuera de las posturas grabadas.
- Secuencia: encima → bajar → cerrar → subir → recuadro → abrir → reposo, con movimiento suave.
- **Hito:** 10 de 10 cubos cogidos en posiciones al azar por todo el recuadro.

### A5 · Órdenes por color ⬜
- «azul» elige el filtro de color.
- **Hito:** con varios cubos en la mesa, coge el pedido.

## Final

### C · Comparar A frente a B ⬜
- Mismos cubos, mismas posiciones y mismas órdenes. Medir aciertos, precisión, tiempo y esfuerzo de preparación (demostraciones frente a calibración).

### D · Combinar ⬜
- La visión clásica localiza el cubo y la IA hace el agarre fino. Línea de investigación actual.

### P · Panel de órdenes 🔄
- **Aplicación nueva, aparte de `robot_app`** (que se queda solo para grabar). **Órdenes por texto libre** (no botones): escribes, por ejemplo, «grab the blue one» y el robot coge ese cubo y lo lleva a su recuadro. Voz desde el 15-dic.
- Es lo que distingue al VLA de ACT: entiende frases distintas a las del entrenamiento, no solo una lista fija de órdenes.
- 14-dic: primera versión (`scripts/panel_ordenes.py`): botones y texto; el modelo se queda cargado (`lerobot-rollout --interactive=true`). Del texto se saca el color y se envía la frase con la que entrenó. Hay una versión para un solo ordenador, con aviso de qué está conectado, en [`so101-pi05-cubos-por-color`](https://github.com/FateEnjoyer/so101-pi05-cubos-por-color). **Falta:** probarlas en el robot y medir si pi0.5 entiende frases libres.
- 15-dic: secuencias («rojo, azul y verde») en la versión de un solo ordenador: pasa al siguiente cubo cuando detecta, por el brazo, que ha dejado el anterior, sin tiempo fijo. **Falta:** probarlo en el robot.
- 15-dic: órdenes por voz con Vosk (local, sin internet), probadas con el simulacro. **Falta:** en el robot.
- Cuándo: en cuanto una de las dos rutas sepa coger por color (B4 o A5).
