# De ACT a un modelo VLA: SmolVLA

## Por qué cambiamos de modelo

**Objetivo de la siguiente fase:** varios cubos de colores en la mesa, y el robot coge el que se le pida («coge el azul»).

**ACT no puede hacerlo.** Sus entradas son solo las imágenes y la posición del brazo: **el texto de la orden no le llega**. Con un solo cubo da igual, pero con varios no tiene forma de saber cuál le piden. Iría al que más se parezca a lo que vio al entrenar, o a uno cualquiera.

**Un VLA (*Vision-Language-Action*) sí.** Combina un modelo que entiende imágenes y texto con una parte que genera movimientos, así que la palabra «azul» de la orden se puede asociar con el cubo azul de la imagen.

### Por qué SmolVLA y no pi0 / pi0.5

| | **SmolVLA** | pi0.5 | pi0 |
|---|---|---|---|
| Tamaño | 450 M | ~4.100 M (según LeRobot al entrenar) | ~3.500 M |
| Afinar en una GPU de portátil | Sí | Solo congelando casi todo (la documentación usa 80 GB) | Igual que pi0.5 |
| Ejecutar en la RTX 4060 (8 GB) | Sin problema | No cabe (solo los pesos en bf16 ocupan ~7-8 GB de los 8) | Muy justo |
| Preentrenado con brazos SO-100/101 | **Sí** | No específicamente | No |
| Generalización | Buena | La mejor | Inferior a pi0.5 |

Para coger cubos y distinguir unos pocos colores, SmolVLA basta, y se entrena y prueba con el material disponible. **pi0.5 queda como siguiente paso** si SmolVLA se queda corto (por ejemplo, si con buenos datos confunde colores) o para órdenes más complejas, y como comparación con el mismo dataset. *11-dic: se entrena ya en paralelo en el GX10, que sí tiene memoria para afinarlo entero (ver [problemas.md](problemas.md#pi05-en-el-gx10-arm-gb10)).*

## Cómo funciona SmolVLA

En cada momento recibe **lo que ve, la orden y cómo está el brazo**, y devuelve **los siguientes movimientos**.

| Entrada / salida | Detalle |
|---|---|
| Imágenes | Cámaras `pinza` y `arriba`, reescaladas a 512×512 |
| Orden de texto | Frase corta: como mucho **48 tokens** |
| Estado | Posición de las 6 articulaciones |
| **Salida** | Tramo de **50 acciones** |

### Sus dos partes

1. **VLM (SmolVLM2-500M):** entiende imagen y texto. Usa sus 16 primeras capas. **Está congelado por defecto**: conserva lo que ya sabe (qué es un cubo, qué es «azul»).
2. **Experto de acciones:** convierte lo que entiende el VLM en movimientos. **Es lo único que se entrena** con nuestros datos (`train_expert_only=True`). Por eso cabe en GPUs modestas.

### Flow matching

ACT predice el tramo de acciones de golpe. SmolVLA parte de **ruido aleatorio y lo refina en 10 pasos** (`num_steps=10`) hasta obtener una trayectoria: la misma idea que los generadores de imágenes por difusión, aplicada a movimientos. Así maneja mejor las tareas en las que hay varias formas válidas de hacer algo.

### Preentrenado y afinado

- `lerobot/smolvla_base`: preentrenado con muchos datasets de la comunidad grabados con brazos SO-100. Sabe en general cómo se mueve un brazo de este tipo.
- **Afinado:** ajustar el experto de acciones con nuestras demostraciones (nuestra mesa, cámaras y tarea).

### Comparación con ACT

| | ACT | SmolVLA |
|---|---|---|
| Lee la orden | No | Sí |
| Parte de un preentrenado | No (desde cero) | Sí |
| Acciones por tramo | 100 | 50 |
| Cómo predice | De golpe | Refinando ruido (10 pasos) |
| Tamaño | 52 M | ~450 M (casi todo congelado) |

## Uso

### Instalación

```bash
conda activate lerobot
pip install 'lerobot[training,smolvla]==0.7.0'   # versión fija: la última publicada (ver nota); [training] trae datasets
```

La guía oficial usa `pip install -e ".[smolvla]"`, pero eso es para quien instala LeRobot desde el código fuente clonado. La versión se fija para que una actualización no rompa datasets, calibraciones ni modelos ya entrenados; se actualiza a propósito, después de probar.

### Entrenamiento

```bash
lerobot-train \
  --policy.path=lerobot/smolvla_base \
  --dataset.repo_id=Panchesco4/so101_bloque_rojo \
  --rename_map='{"observation.images.arriba": "observation.images.camera1", "observation.images.pinza": "observation.images.camera2"}' \
  --batch_size=16 --steps=20000 --save_freq=5000 \
  --policy.device=cuda --policy.push_to_hub=false \
  --output_dir=outputs/train/smolvla_bloque_rojo --job_name=smolvla_bloque_rojo
```

| Parámetro | Para qué |
|---|---|
| `--policy.path` | Punto de partida: el preentrenado, con su configuración |
| `--rename_map` | `smolvla_base` espera cámaras `camera1`, `camera2`…; traduce `arriba` y `pinza`. Sin esto falla con *feature mismatch* |
| `--batch_size` | Ejemplos por paso: más es más estable, pero usa más memoria |
| `--steps` | Cuántas veces se ajusta el modelo (la guía usa 20.000; ≈4 h en una A100) |
| `--save_freq` | Cada cuántos pasos se guarda una copia |

### Ejecución en el robot

Con `lerobot-rollout`, como ACT pero **sin** sus opciones de suavizado (`temporal_ensemble_coeff` no existe en SmolVLA: da error). Ver `scripts/probar_smolvla.sh`:
- `--task="..."`: **exactamente la misma frase** que en el dataset (entre comillas dobles dentro del valor: LeRobot lo lee como YAML).
- El mismo `--rename_map` que al entrenar.
- `--inference.type=rtc --inference.rtc.execution_horizon=20`: sin pausas entre tramos.

## Lo que dice la guía sobre los datos

- Unos **50 episodios** como punto de partida; **con 25 el resultado fue malo**.
- Su dataset de ejemplo: 50 episodios en 5 posiciones del cubo (10 por posición). Hace falta **suficiente variedad y repetición de cada caso**.

Para la fase de colores esto significa:
1. Todos los cubos en la mesa en cada episodio; la orden dice cuál coger.
2. Posiciones mezcladas, para que no aprenda «izquierda» en vez de «azul».
3. Episodios repartidos por igual entre colores. *Al final se grabó por tandas de un color (25 cada una) con posiciones sorteadas en cada episodio, en vez de posiciones fijas intercaladas.*
4. Órdenes en inglés: el modelo de lenguaje lo entiende mejor.

## Experimento 1: SmolVLA con el dataset del cubo rojo

Antes de grabar el dataset de colores: afinar SmolVLA con los 40 episodios del cubo rojo (un solo cubo, una sola orden) y probar:

1. Solo el cubo rojo, orden «rojo»: ¿funciona igual que ACT?
2. Solo un cubo azul, orden «azul»: ¿coge un cubo que no ha visto?
3. Rojo y azul a la vez, orden «azul»: ¿hace caso a la orden?

**Hipótesis:** la 1 sí; la 3 probablemente no. El VLM sabe qué es «azul», pero el experto de acciones nunca ha visto que cambiar la orden cambie la acción correcta. Si la 3 falla, queda demostrado por qué hace falta el dataset de colores.

**Resultado (11-dic-2026, paso 20.000):** la hipótesis se cumple.

1. Rojo: coge el cubo y lo deja en el recuadro, como ACT. Va a tirones: tarda unos 140 ms en cada tramo de 50 acciones y el robot se para. Con `--inference.type=rtc` el bucle va a 30 Hz sin pausas, pero se notan los empalmes. ACT iba más suave porque predice en cada fotograma y promedia (`temporal_ensemble`), cosa que SmolVLA no puede hacer.
2. Solo el azul, orden «azul»: lo coge y lo deja. No prueba que distinga colores: estaba en la misma posición que el rojo del entrenamiento.
3. Rojo y azul a la vez, orden «azul»: va a un punto entre los dos cubos y no coge nada. La orden no le sirve para elegir. **Hace falta el dataset de colores.**
