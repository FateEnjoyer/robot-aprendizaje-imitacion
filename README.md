# Un robot que aprende mirando: SO-101 + LeRobot

Le pides «coge el cubo verde» y el brazo lo busca entre cuatro, lo coge y lo deja en su recuadro. Nadie ha programado esos movimientos: **los aprendió copiando 100 demostraciones hechas a mano**.

![El brazo coge el cubo verde entre cuatro y lo deja en su recuadro](docs/media/demo_colores_verde.gif)

*El robot solo, sin nadie manejándolo (GIF al doble de velocidad). [Ver a velocidad real](docs/media/demo_colores_verde.mp4).*

## Cómo funciona

1. **Enseñar.** Una persona mueve un brazo, el *maestro*, y otro igual, el *seguidor*, lo copia. Mientras, se graban dos cámaras y la posición de cada articulación. Cada grabación es una demostración.
2. **Entrenar.** Con esas grabaciones, una red neuronal aprende qué movimiento toca según lo que ve y lo que se le pide.
3. **Ejecutar.** Se quita el maestro. El modelo mira por las cámaras y mueve el seguidor él solo.

Esto se llama **aprendizaje por imitación**. Todo se hace con [LeRobot](https://github.com/huggingface/lerobot), la librería de robótica de Hugging Face.

## Resultados

Se han probado tres modelos, de menos a más capaz:

| Modelo | Tarea | ¿Entiende órdenes? | Resultado en el robot |
|---|---|---|---|
| **ACT** | Un solo cubo rojo a su recuadro | No, siempre hace lo mismo | ✅ Lo hace solo y con fluidez. Falla más si el cubo está en los extremos |
| **SmolVLA** | El cubo del color pedido, entre cuatro | Sí, pero no las aprovecha | ❌ Lo deja en el recuadro correcto, pero casi siempre coge otro cubo |
| **pi0.5** | El cubo del color pedido, entre cuatro | Sí | ✅ **11 de 11** en las primeras pruebas (azul 5, rojo 2, amarillo 2, verde 2) |

SmolVLA y pi0.5 aprendieron con **las mismas 100 demostraciones**. Así que las grabaciones bastaban, y la diferencia está en el modelo y en cómo se entrenó cada uno. Son pocas pruebas todavía: el objetivo es llegar a 10 por color.

<details>
<summary>Ver la primera tarea: ACT con un solo cubo</summary>

![El brazo coge el bloque rojo y lo deja en el recuadro](docs/media/demo_cubo_rojo.gif)

*GIF al doble de velocidad. [Ver a velocidad real](docs/media/demo_cubo_rojo.mp4).*
</details>

## Modelos y grabaciones

Están publicados en Hugging Face y se pueden descargar sin cuenta:

| Tarea | Grabaciones | Modelo |
|---|---|---|
| Cubos por color | [so101_colores](https://huggingface.co/datasets/Panchesco4/so101_colores): 100 demostraciones, 25 por color | [pi05_so101_colores](https://huggingface.co/Panchesco4/pi05_so101_colores) (pi0.5) |
| Bloque rojo | [so101_bloque_rojo](https://huggingface.co/datasets/Panchesco4/so101_bloque_rojo): 40 demostraciones | [act_bloque_rojo](https://huggingface.co/Panchesco4/act_bloque_rojo) (ACT) |

## El montaje

| Pieza | Para qué |
|---|---|
| 2 brazos SO-101 | El maestro, que mueve la persona, y el seguidor, que hace la tarea |
| 2 cámaras USB | Una en la pinza y otra arriba, que ve toda la mesa |
| Tapete y 4 cubos | Los cubos van en el centro y cada color tiene su recuadro |
| Portátil con RTX 4060 (8 GB) | Graba, mueve los brazos y ejecuta ACT y SmolVLA |
| Equipo con más memoria | Ejecuta pi0.5, que no cabe en 8 GB. Aquí, un ASUS Ascent GX10 conectado por cable al portátil |

Programas: Ubuntu 24.04 y LeRobot 0.7.0. Cada modelo se entrenó en un sitio: ACT en la nube de Hugging Face, SmolVLA en un portátil con RTX 4090 y pi0.5 en el GX10.

## Usar los scripts

> Están hechos para **este** montaje. Con otros brazos o cámaras, cambia primero los puertos en `scripts/robots_comun.sh`.

**Antes de empezar**, con LeRobot instalado en un entorno de conda llamado `lerobot`, descarga el repositorio y copia los scripts a tu carpeta personal, que es donde se buscan unos a otros:
```
cd ~ && git clone https://github.com/FateEnjoyer/robot-aprendizaje-imitacion && cp robot-aprendizaje-imitacion/scripts/*.{sh,py} ~/
```

| Quiero… | Comando |
|---|---|
| Calibrar los brazos (solo la primera vez) | `bash ~/calibrar.sh` |
| Manejar el robot sin grabar | `bash ~/practicar.sh` |
| Grabar 40 demostraciones del bloque rojo | `bash ~/grabar_bloque.sh 40` |
| Grabar 25 demostraciones del cubo rojo entre cuatro | `bash ~/grabar_colores.sh red 25` |
| Entrenar ACT en la nube | `bash ~/robot-aprendizaje-imitacion/scripts/entrenamiento/entrenar_en_hf.sh` |
| Que el robot haga la tarea del bloque rojo (ACT) | `bash ~/probar_modelo.sh final 0` (descarga el modelo la primera vez) |
| Pedirle colores con botones (pi0.5) | `bash ~/probar_pi05.sh panel`, con el modelo ya en marcha en el otro equipo |

`Ctrl+C` para el robot, que vuelve a su posición de reposo. Los colores van en inglés (`red`, `blue`, `green`, `yellow`) porque las órdenes se grabaron así.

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
