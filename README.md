# Robot por aprendizaje por imitación (SO-101 + LeRobot)

Brazo robótico **SO-101** que aprende una tarea copiando demostraciones humanas: se teleopera con un segundo brazo (maestro), se graban los episodios con dos cámaras, se entrena una red neuronal (**ACT**; para seguir órdenes de texto, los VLA **SmolVLA** y **pi0.5**) y el robot repite la tarea solo.

![El SO-101 coge el cubo verde entre cuatro y lo deja en su recuadro](docs/media/demo_colores_verde.gif)

*Orden: «coge el verde». pi0.5 elige el cubo entre los cuatro, lo deja en su recuadro y vuelve a reposo, solo (GIF a velocidad ×2). [Vídeo a velocidad real](docs/media/demo_colores_verde.mp4).*

**Primera tarea (hecha):** coger el bloque rojo y dejarlo en el recuadro de borde rojo. ACT la completa de forma autónoma y con movimiento fluido (10-dic-2026).
**Fase actual (14-dic-2026):** 4 cubos de colores en la mesa y el robot coge el que pide la orden de texto. Con el mismo dataset de 100 episodios, **pi0.5 lo consigue (11 de 11 en las primeras pruebas)**; SmolVLA casi nunca acierta el color.

![El SO-101 coge el bloque rojo y lo deja en el recuadro, solo](docs/media/demo_cubo_rojo.gif)

*Primera tarea: ACT con un solo cubo (GIF a velocidad ×2). [Vídeo completo a velocidad real](docs/media/demo_cubo_rojo.mp4).*

## Material

| Pieza | Detalle |
|---|---|
| Brazos | 2 × SO-101: seguidor (`bravo_follower`) y maestro (`bravo_leader`), servos Feetech, USB serie CH343 |
| Cámaras | 2 × USB2.0_CAM1 (Sonix): **pinza** (en la muñeca) y **arriba** (vista cenital), 640×480 MJPG a 30 fps. Pinza con exposición manual 80 (la fija `robots_comun.sh` en cada grabación y prueba); arriba en automático |
| Ordenador | Portátil Acer Nitro, RTX 4060 Laptop 8 GB, Ubuntu 24.04 |
| Software | LeRobot 0.7.0 (entorno conda `lerobot`, Python 3.12) |
| Entrenamiento | Hugging Face Jobs (ACT), portátil con RTX 4090 (SmolVLA), ASUS Ascent GX10 (pi0.5) |

## Datos y modelo

**Cubos por color (pi0.5)**
- Dataset: [`Panchesco4/so101_colores`](https://huggingface.co/datasets/Panchesco4/so101_colores) (100 episodios, 25 por color)
- Modelo: [`Panchesco4/pi05_so101_colores`](https://huggingface.co/Panchesco4/pi05_so101_colores) (pi0.5, 8 000 pasos, lote 32)

**Bloque rojo (ACT)**
- Dataset: [`Panchesco4/so101_bloque_rojo`](https://huggingface.co/datasets/Panchesco4/so101_bloque_rojo) (40 episodios de 20 s, 30 fps)
- Modelo: [`Panchesco4/act_bloque_rojo`](https://huggingface.co/Panchesco4/act_bloque_rojo) (ACT, 20 000 pasos, lote 8)

## Uso rápido

```bash
bash scripts/calibrar.sh              # solo si se recalibran los brazos
bash scripts/practicar.sh             # teleoperar viendo las cámaras, sin grabar
bash scripts/grabar_bloque.sh 40      # grabar episodios (continúa si ya hay)
bash scripts/entrenamiento/entrenar_en_hf.sh   # entrenar en la nube (config arriba del script)
bash scripts/probar_modelo.sh final 0 # ejecutar el modelo (0 = sin límite de tiempo; Ctrl+C para parar)
bash scripts/grabar_colores.sh red 25 # grabar colores con la guía de colocación
bash scripts/probar_smolvla.sh <modelo> 0 blue  # probar SmolVLA con una orden y apuntar el resultado
bash scripts/probar_pi05.sh panel     # pi0.5 con el panel de colores (el modelo corre en el GX10)
bash scripts/revisar.sh               # revisión diaria: sintaxis, enlaces, copias en ~, simulación del IK, git
bash scripts/robot_app/app.sh         # app web: cámaras en vivo + botones (http://127.0.0.1:8765)
```

`scripts/robots_comun.sh` reúne los puertos de los brazos, las cámaras y la tarea; lo cargan todos los demás. Los scripts lo buscan en `~` (igual que `grabar_avisos.py` y `exposicion_pinza.py`): copiar esos tres a la carpeta personal antes de usarlos.
Las cámaras se identifican por **puerto USB del portátil** (pinza = puerto 2, arriba = puerto 4), no por `/dev/videoN`.

## Fuera del repo

- URDF del SO-101 (para la cinemática): `git clone https://github.com/TheRobotStudio/SO-ARM100 ~/so101_urdf_src/repo` (se usa `Simulation/SO101/so101_new_calib.urdf`).
- Datasets en `~/datasets/` y modelos en `~/modelos/` (no se suben a git).
- Los scripts de entrenamiento en otros equipos bajan el dataset del portátil por la red local; la IP por defecto (192.168.1.60) es la del portátil.

## Documentación

- [Hoja de ruta](docs/hoja_de_ruta.md): etapas e hitos hasta el objetivo final.
- [Bitácora](docs/bitacora.md): avances por fecha.
- [Problemas y soluciones](docs/problemas.md): lo que falló, por qué y cómo se arregló.
- [De ACT a SmolVLA](docs/smolvla.md): por qué hace falta un modelo VLA para elegir cubos por color, cómo funciona y cómo se usa.

## Próximos pasos

Ver la [hoja de ruta](docs/hoja_de_ruta.md). En curso: completar las pruebas de pi0.5 por color (B4) y probar el [repositorio portátil](https://github.com/FateEnjoyer/so101-pi05-cubos-por-color), con el modelo, las cámaras y el brazo en un solo ordenador.
