# Puntos tocados con la pinza (10-dic-2026)

Cinemática directa (URDF `so101_new_calib.urdf` + `RobotKinematics`, marco `gripper_frame_link`), pinza vertical y cerrada rozando el tapete. Ejes del URDF, origen en la base del robot.

| Punto (recuadro blanco central) | X (cm) | Y (cm) | Z (cm) | Articulaciones (°) pan, lift, elbow, wrist_flex, wrist_roll |
|---|---|---|---|---|
| Esquina superior izquierda | 39,0 | 2,6 | −1,6 | −4,3, 62,8, −52,7, 49,0, −1,4 |
| Esquina superior derecha | 38,0 | −11,0 | −1,7 | 18,0, 66,7, −58,7, 49,4, −1,5 |
| Esquina inferior izquierda | 29,9 | 3,3 | −0,5 | −7,3, 66,1, −71,3, 98,3, 3,4 |
| Esquina inferior derecha | 28,3 | −11,1 | −0,1 | 23,7, 53,9, −50,8, 85,8, 24,0 |

Comprobación frente a la regla (16 × 10,5 cm):
- Ángulo entre lados: **90,2°** ✅. Z al tocar el tapete: entre −0,5 y −1,7 cm ✅.
- Lados: **13,6 × 9,1 cm**, un ~14 % más pequeños en ambos ejes ❌. Error sistemático: o la medida con regla o la escala del modelo del brazo.
- **Las esquinas superiores (~39 cm de la base) no se alcanzan con la pinza vertical**: se tocaron inclinadas (muñeca ~49° frente a ~90-98° abajo). Con la pinza inclinada, lo que toca el tapete no es el punto calculado, así que esas medidas están desviadas. Además indica que la zona lejana está **al límite del alcance** para agarrar desde arriba.
- Lado inferior (dos esquinas casi verticales): **14,5 cm** frente a 16 cm (~9 % menos). Queda un error sistemático menor.
- Pendiente: tocar el 0 y el 10 de una regla puesta sobre el tapete para saber cuál de las dos falla.

## Comprobación con la cámara: ¿la regla o el robot?

4 cubos de 2,5 cm en fila (10 cm) pegados al lado derecho del recuadro, empezando en la raya de arriba. Con la calibración de la cámara (que usa la medida de la regla, 10,5 cm), el borde donde se apoya el último cubo sale a **10,25 cm**: la fila de 10 cm casi llena el lado, como corresponde a 10,5 cm. Si el lado midiera 9,1 cm (lo que dice el robot), la fila se saldría del recuadro, y no lo hace.

**Conclusión: la medida con la regla es correcta y el error está en el robot** (modelo URDF frente a la calibración de las articulaciones), que mide entre un 9 % y un 14 % de menos.

![Fila de cubos](../docs/media/a3_fila_cubos.jpg)

## Ajuste por mínimos cuadrados (identificación de parámetros)

Incógnitas: posición y giro del tapete respecto al robot (y altura de la mesa) y, opcionalmente, desfases en el cero de las articulaciones. Ojo: la Y del tapete (hacia abajo en la imagen) hay que invertirla para que los ejes sean de mano derecha, como los del robot.

| Modelo | Error medio | Error máx. | Notas |
|---|---|---|---|
| Sin desfases | 1,33 cm | 1,60 cm | Esquina TL del recuadro en X = 39,6, Y = 3,5 cm; giro −94°; mesa Z = −1,0 |
| Desfase en lift y elbow | 0,78 cm | 1,13 cm | lift −2,3°, elbow −8,1°; pero la mesa sale a Z = +2,8 (sospechoso) |
| Desfase en lift, elbow y wrist_flex | 0,73 cm | 1,12 cm | Desfases muy distintos al caso anterior: **no se pueden identificar con 4 puntos** |

Conclusión: con 4 puntos (2 de ellos tocados con la pinza inclinada) el error baja a ~1,3 cm sin tocar el modelo, pero no hay datos suficientes para saber qué articulación está desfasada. Próxima sesión: **8-10 puntos**, todos con la pinza vertical, repartidos por la zona alcanzable y **a distintas alturas** (encima de cubos de 2,5 cm, que da una Z conocida).

## Segunda tanda (8 puntos) y calibración final

Puntos en `puntos_robot_10dic_sesion2.txt`: 3 esquinas del recuadro, la cruz central, encima de un cubo en la cruz (altura 2,5 cm) y los centros de las zonas roja, amarilla y verde. ⚠️ Quien opera ve el tapete desde el lado contrario a la cámara: su «superior izquierda» es la inferior derecha de la imagen. En el ajuste se usan las coordenadas de la imagen (`tapete.json`).

- Altura: cubo − mesa = **2,7 cm** (real 2,5). La vertical sale bien.
- Sin desfases: error medio 0,92 cm. Con un desfase de **−7,3° en `elbow_flex`**: **error medio 0,27 cm, máximo 0,74 cm**. Un desfase solo en lift o en wrist_flex encaja casi igual: con estos puntos no se distingue del todo, pero un único desfase basta.
- Resultado guardado en `robot_tapete.json` (desfase + transformación tapete → robot). Los puntos de la primera tanda (pinza inclinada) no entran en el ajuste final.
- **Validación con un punto que no entró en el ajuste:** centro de la zona azul (que en `tapete.json` estaba puesta por simetría). Con la calibración sale en (21,5, −1,7) cm frente a (21,5, −2,0) esperado: **3 mm de error**. Confirma la calibración y la posición de la zona azul.
