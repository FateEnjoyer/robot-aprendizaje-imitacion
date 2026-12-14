# Un robot que aprende mirando: SO-101 + LeRobot

Le pides «coge el cubo verde» y el brazo lo busca entre cuatro, lo coge y lo deja en su recuadro. Nadie ha programado esos movimientos: **los aprendió copiando 100 demostraciones hechas a mano**.

![El brazo coge el cubo verde entre cuatro y lo deja en su recuadro](docs/media/demo_colores_verde.gif)

*El robot solo, sin nadie manejándolo (GIF al doble de velocidad). [Ver a velocidad real](docs/media/demo_colores_verde.mp4).*

## Cómo funciona

1. **Enseñar.** Una persona mueve un brazo, el *maestro*, y otro igual, el *seguidor*, lo copia. Mientras, se graban dos cámaras y la posición de cada articulación. Cada grabación es una demostración.
2. **Entrenar.** Con esas grabaciones, una red neuronal aprende qué movimiento toca según lo que ve y lo que se le pide.
3. **Ejecutar.** Se quita el maestro. El modelo mira por las cámaras y mueve el seguidor él solo.

Esto se llama **aprendizaje por imitación**. Se hace con [LeRobot](https://github.com/huggingface/lerobot), un programa gratuito y abierto para enseñar a robots.

## Resultados

Se han probado tres **modelos**, que son tres tipos de red neuronal para robots. ACT es el más sencillo: aprende una tarea y siempre hace esa. SmolVLA y pi0.5 son más grandes y además leen una orden escrita.

| Modelo | Qué se le pide | Resultado en el robot |
|---|---|---|
| **ACT** | Nada: siempre lleva el único cubo, rojo, a su recuadro | ✅ Lo hace solo y con fluidez. Falla más si el cubo está en los extremos |
| **SmolVLA** | El cubo de un color, entre cuatro | ❌ Casi siempre coge el cubo que no es, aunque lo deja en el recuadro correcto |
| **pi0.5** | El cubo de un color, entre cuatro | ✅ Acertó las **11 pruebas** (azul 5, rojo 2, amarillo 2, verde 2) |

SmolVLA y pi0.5 vieron las mismas 100 demostraciones, y aun así solo uno aprendió a distinguir el cubo. Son pocas pruebas todavía: el objetivo es llegar a 10 por color.

### ¿Qué modelo elegir?

- **Siempre la misma tarea, con un solo objeto:** empieza por **ACT**. Se entrena en minutos y funciona en un portátil con 8 GB de memoria gráfica.
- **Elegir un objeto según la orden, por ejemplo por color:** empieza por **pi0.5**. Con las mismas 100 demostraciones acertó donde SmolVLA fallaba. A cambio, necesita un equipo con más memoria y muchas más horas de entrenamiento.

Es lo que ha funcionado en este montaje, no una comparación general: SmolVLA solo se probó con una configuración, con la parte de visión congelada (sin entrenar).

<details>
<summary>Ver la primera tarea: ACT con un solo cubo</summary>

![El brazo coge el bloque rojo y lo deja en el recuadro](docs/media/demo_cubo_rojo.gif)

*GIF al doble de velocidad. [Ver a velocidad real](docs/media/demo_cubo_rojo.mp4).*
</details>

## Qué hace falta

| Pieza | Para qué |
|---|---|
| 2 brazos SO-101 | El maestro, que mueve la persona, y el seguidor, que hace la tarea |
| 2 cámaras USB | Una en la pinza y otra arriba, que ve toda la mesa |
| Tapete y 4 cubos | Los cubos van en el centro y cada color tiene su recuadro |
| Ordenador con Ubuntu y tarjeta gráfica NVIDIA | Graba, mueve los brazos y ejecuta el modelo |

**¿Qué ordenador?** Lo que manda es la memoria gráfica, porque el modelo tiene que caber en ella. Estos son los equipos que se han usado:

| Equipo | Memoria para el modelo | Para qué se usó |
|---|---|---|
| Portátil Acer Nitro, RTX 4060 | 8 GB | Grabar, mover el robot y ejecutar ACT y SmolVLA |
| Portátil con RTX 4090 | 16 GB | Entrenar SmolVLA |
| ASUS Ascent GX10, un miniordenador para inteligencia artificial | 128 GB, compartidos con el sistema | Entrenar pi0.5 (ocupó 48 GB) y ejecutarlo, conectado por cable al portátil que mueve el brazo |

pi0.5 no cabe en 8 GB. Para ejecutarlo calculamos que bastan 12 GB o más, pero aún no se ha probado.

**¿Cuánto se tarda en grabar?** Las 100 demostraciones de colores suman unos 20 minutos de vídeo, más el tiempo de recolocar los cubos entre una y otra.

## Cómo se entrenó cada modelo

| | ACT | SmolVLA | pi0.5 |
|---|---|---|---|
| Demostraciones | 40, con un cubo rojo | 100, con cuatro colores | Las mismas 100 |
| Punto de partida | De cero | `smolvla_base`, ya entrenado con otros robots | `pi05_base`, ya entrenado con otros robots |
| Tamaño del modelo | 52 millones de parámetros | 450 millones | 4.143 millones |
| Parte que se entrena | Todo | Solo la que decide los movimientos, unos 100 millones. La que mira y lee queda congelada | Todo |
| Pasos | 20.000 | 30.000 | 8.000 |
| Lote (ejemplos por paso) | 8 | 32 | 32 |
| Ritmo de aprendizaje | 1e-5 | 1e-4 | 2,5e-5 |
| Movimientos que planea de una vez | 100 (3,3 s) | 50 (1,7 s) | 50 (1,7 s) |
| Tarjeta gráfica | NVIDIA H200, en la nube | RTX 4090 de portátil | GB10, la del ASUS Ascent GX10 |
| Velocidad | Unos 21 pasos por segundo | 1,7 pasos por segundo | 20,5 segundos por paso |
| **Tiempo total** | **Unos 16 minutos** | **Unas 5 horas** | **Unas 46 horas** |

**Por qué tardan tan distinto:** el tiempo es el número de pasos por lo que cuesta cada uno. pi0.5 da menos pasos que los demás, pero en cada uno ajusta unas 80 veces más parámetros que ACT y con cuatro veces más ejemplos. Además, cada modelo se entrenó en un equipo distinto, así que los tiempos no sirven para comparar las tarjetas entre sí.

**Por qué 8.000 pasos en pi0.5:** en casos publicados con este mismo brazo, con muchos más pasos el modelo memoriza las grabaciones y empeora.

En los tres se cambiaron al azar el brillo y otros detalles de la imagen, para que aguanten cambios de luz. Los ajustes completos están en el [`train_config.json` de pi0.5](https://huggingface.co/Panchesco4/pi05_so101_colores/blob/main/train_config.json) y en los scripts de [`scripts/entrenamiento`](scripts/entrenamiento).

## Probarlo con tu robot

> Los scripts están hechos para **este** montaje: tendrás que cambiar los nombres de tus brazos y cámaras.

**1. Instala LeRobot 0.7.0** con [su guía](https://huggingface.co/docs/lerobot/installation), en un entorno de conda llamado `lerobot`.

**2. Descarga este repositorio** y copia los scripts a tu carpeta personal, que es donde se buscan unos a otros:
```
cd ~ && git clone https://github.com/FateEnjoyer/robot-aprendizaje-imitacion && cp robot-aprendizaje-imitacion/scripts/*.{sh,py} ~/
```

**3. Dile a los scripts cuáles son tus brazos y tus cámaras.** Ahora llevan escritos los de este proyecto, y cada aparato tiene un nombre distinto. Primero se averiguan y después se copian en dos archivos.

*Averiguar los nombres.* Empieza con todo desenchufado y ve de uno en uno:

| Enchufa solo… | Pega esto | Apunta lo que sale como |
|---|---|---|
| El brazo seguidor | `ls /dev/serial/by-id/*` | `F` |
| El brazo maestro | `ls /dev/serial/by-id/*` | `L` |
| La cámara de la pinza | `ls /dev/v4l/by-path/*-video-index0` | `PINZA` |
| La cámara de arriba | `ls /dev/v4l/by-path/*-video-index0` | `ARRIBA` |

Si el portátil tiene cámara propia, también sale: es la que aparece sin nada enchufado, no la apuntes. Si una cámara sale dos veces, usa la línea que no lleva `usbv2`. El nombre de una cámara depende del USB donde está, así que enchúfala siempre en el mismo.

*Copiarlos.* Abre el primer archivo:
```
nano ~/robots_comun.sh
```
Cerca del principio están estas cuatro líneas. Cambia solo lo que va después de `F=`, de `L=` y de `readlink -f`:
```
F=/dev/serial/by-id/NOMBRE_DEL_SEGUIDOR
L=/dev/serial/by-id/NOMBRE_DEL_MAESTRO
PINZA=$(readlink -f /dev/v4l/by-path/NOMBRE_DE_LA_CÁMARA_DE_LA_PINZA)
ARRIBA=$(readlink -f /dev/v4l/by-path/NOMBRE_DE_LA_CÁMARA_DE_ARRIBA)
```
Guarda con `Ctrl+O` y Enter, y sal con `Ctrl+X`. Después haz lo mismo con `nano ~/calibrar.sh`, que solo tiene `F` y `L`.

**4. Sigue este orden:**

| Paso | Comando | Qué pasa |
|---|---|---|
| Calibrar | `bash ~/calibrar.sh` | Le enseñas a cada brazo hasta dónde llega. Te guía por la terminal. Solo la primera vez |
| Practicar | `bash ~/practicar.sh` | Mueves el maestro y el seguidor te copia, sin grabar |
| Grabar | `bash ~/grabar_bloque.sh 40` | Graba 40 demostraciones con un cubo rojo |
| Entrenar | `bash ~/robot-aprendizaje-imitacion/scripts/entrenamiento/entrenar_en_hf.sh` | Entrena ACT en la nube de Hugging Face. Necesita cuenta y es de pago. Antes, sube tus grabaciones (abajo) |
| Ejecutar | `bash ~/probar_modelo.sh final 0` | El robot lo hace solo. `final` es el modelo terminado y `0`, sin límite de tiempo |

**Para usar tus grabaciones y no las de este proyecto:** súbelas con esta línea, cambiando `TU_USUARIO`:
```
hf upload TU_USUARIO/so101_bloque_rojo ~/datasets/so101_bloque_rojo --repo-type dataset
```
Después cambia `Panchesco4` por tu usuario en `DATASET` y `REPO_MODELO`, al principio de `entrenar_en_hf.sh`. Ese archivo trae los valores de otro intento: para repetir el entrenamiento que funcionó, pon los que indica su comentario del principio. Al terminar, copia tu modelo a `~/modelos/act_bloque_rojo/final/pretrained_model`. Si esa carpeta no existe, `probar_modelo.sh` intenta descargar el de este proyecto, que es privado, y falla.

Para parar, `Ctrl+C`: el brazo vuelve a su postura de reposo. No metas las manos mientras se mueve.

**Para elegir por color** se graba con `bash ~/grabar_colores.sh red 25`, y lo mismo con `blue`, `green` y `yellow`. El modelo pi0.5 se pone en marcha en el equipo con más memoria (`scripts/servidor_pi05.sh`) y en el portátil se abre un panel con un botón por color: `bash ~/probar_pi05.sh panel`. Es la parte más atada a este montaje; antes de intentarlo, lee [qué dio problemas](docs/problemas.md#servirlo-por-red-lerobot-policy-server).

## Modelos y grabaciones

Están publicados en [Hugging Face](https://huggingface.co), una web para compartir modelos y datos de inteligencia artificial. Se pueden descargar sin cuenta, menos el modelo ACT, que aún es privado:

| Tarea | Grabaciones | Modelo |
|---|---|---|
| Cubos por color | [so101_colores](https://huggingface.co/datasets/Panchesco4/so101_colores): 100 demostraciones, 25 por color | [pi05_so101_colores](https://huggingface.co/Panchesco4/pi05_so101_colores) (pi0.5) |
| Bloque rojo | [so101_bloque_rojo](https://huggingface.co/datasets/Panchesco4/so101_bloque_rojo): 40 demostraciones | `act_bloque_rojo` (ACT, privado) |

## Saber más

| Documento | Qué cuenta |
|---|---|
| [Hoja de ruta](docs/hoja_de_ruta.md) | Las etapas del proyecto, qué está hecho y qué falta |
| [Bitácora](docs/bitacora.md) | El día a día: qué se probó y qué salió |
| [Problemas y soluciones](docs/problemas.md) | Lo que falló, por qué y cómo se arregló. Útil si montas algo parecido |
| [De ACT a SmolVLA](docs/smolvla.md) | Por qué hace falta otro tipo de modelo para entender órdenes |

## Qué viene ahora

- Completar las pruebas de pi0.5 hasta 10 por color.
- Tenerlo todo en un solo ordenador: modelo, cámaras y brazo. La versión está hecha, falta probarla con el robot.
- Comprobar si entiende frases distintas a las que aprendió.
