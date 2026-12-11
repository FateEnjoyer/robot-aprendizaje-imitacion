"""A3 · Cinemática inversa: lleva la punta de la pinza a un punto del tapete, a una altura sobre la mesa.
Calcula los ángulos (posición primero; la pinza, lo más vertical que permita el brazo), va DESPACIO en línea recta
en ángulos de motor, espera y vuelve a la postura de partida. Ctrl+C durante el movimiento: se para donde está.
Uso: python ir_a_punto.py azul [altura_cm=8] [--simular] [--bajar=1.5]   (zonas: amarillo rojo verde azul cruz)
     python ir_a_punto.py 8 5.25 [altura_cm=8] [--simular] [--bajar=1.5]  (x y del tapete en cm, como en tapete.json)
--bajar=H: una vez arriba, abre la pinza y baja en vertical hasta H cm sobre la mesa; cierra, lo sube, espera, lo deja y vuelve.
"""
import json, math, os, sys, time
import numpy as np
from lerobot.model.kinematics import RobotKinematics

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
URDF = os.path.expanduser("~/so101_urdf_src/repo/Simulation/SO101/so101_new_calib.urdf")
F = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B3E090058-if00"
ARTIC = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
LIM = np.array([[-110, 110], [-100, 100], [-96.8, 96.8], [-95, 95]])  # grados del URDF (pan, lift, elbow, wrist_flex)
VEL = 15        # grados/s de la articulación que más se mueve
VEL_BAJADA = 6  # grados/s al bajar hacia la mesa
PINZA_ABIERTA = 30  # como al coger en el dataset de colores (abre ~30)
H_MIN = 1.5     # cm sobre la mesa: no baja de aquí
AGARRES = {"azul": [-24.1, 53.5, -49.0, 88.1, -23.6]}  # motores (°) con la pinza CERRADA sobre el cubo, puesta a mano
# con el maestro (11-dic, ver_punta.py). Con --bajar en una zona de esta lista se baja a esta postura exacta, sin cálculo:
# el modelo 3D se equivocó dos veces con la posición de los dedos.
AJUSTE_AGARRE = {"azul": (0.5, 0.0)}  # cm del tapete sobre la postura grabada (11-dic: al reproducirla quedó ~5 mm
# hacia el amarillo, -x; el brazo cede distinto movido por el programa que llevado con el maestro)
PINZA_CERRADA = 0  # cierra hasta que el cubo la para: LeRobot limita la pinza al 50 % de fuerza
INCLINACION_MAX = 35  # ° abajo: más inclinada, los dedos rozan antes que la punta calculada
ERROR_MAX = 0.3  # cm: si el cálculo no llega a menos de esto, no se mueve

tap = json.load(open(os.path.join(RAIZ, "calibracion", "tapete.json")))
cal = json.load(open(os.path.join(RAIZ, "calibracion", "robot_tapete.json")))
OFF = np.array([cal["desfase_grados"][a] for a in ARTIC]); T = cal["tapete_a_robot"]; g = math.radians(T["giro_grados"])
kin = RobotKinematics(URDF, target_frame_name="gripper_frame_link", joint_names=ARTIC)

def tapete_a_robot(x, y, h):
    c, s = math.cos(g), math.sin(g)
    return np.array([c * x + s * y + T["tx_cm"], s * x - c * y + T["ty_cm"], T["z_mesa_cm"] + h])  # R(g) @ [x, -y]

def inclinacion(Fm):
    return math.degrees(math.acos(max(-1, min(1, -Fm[2, 2]))))

def resolver(p, roll=0.0, w=0.2, q0=None):
    """Ángulos del modelo (grados) para llevar la punta a p (cm, ejes del robot). Devuelve (q, error_cm, inclinación°).
    El IK de LeRobot exige la orientación completa y la muñeca topa en 95°: aquí, mínimos cuadrados con la posición
    como prioridad y la inclinación como penalización suave. Con q0, primero intenta seguir desde esa postura
    (en la bajada evita saltar a otra solución entre puntos)."""
    def res(q):
        Fm = kin.forward_kinematics(q); return np.r_[Fm[:3, 3] * 100 - p, w * inclinacion(Fm) / 10]
    mejor = None
    pan = -math.degrees(math.atan2(p[1], p[0]))  # signo: pan + gira hacia Y negativa
    semillas = ([q0[:4]] if q0 is not None else []) + [np.r_[pan, s] for s in ([50, -50, 90], [30, -30, 60], [60, -70, 95], [0, 0, 45])]
    for k, s in enumerate(semillas):
        q = np.r_[s, roll]
        for _ in range(60):
            r = res(q); J = np.zeros((4, 4))
            for j in range(4):
                d = np.zeros(5); d[j] = 0.1; J[:, j] = (res(q + d) - r) / 0.1
            q[:4] = np.clip(q[:4] + np.linalg.solve(J.T @ J + 0.01 * np.eye(4), -J.T @ r), LIM[:, 0], LIM[:, 1])
        Fm = kin.forward_kinematics(q); e = np.linalg.norm(Fm[:3, 3] * 100 - p)
        if mejor is None or (e, inclinacion(Fm)) < (mejor[1], mejor[2]):
            mejor = (q.copy(), e, inclinacion(Fm))
        if k == 0 and q0 is not None and e < ERROR_MAX:
            return mejor   # sigue la misma solución
    return mejor

def ejes_pinza(q):
    """Ejes horizontales de la pinza en el tapete (unitarios) en la postura q: x de gripper_link y su perpendicular."""
    kin.forward_kinematics(q); ex = kin.robot.get_T_world_frame("gripper_link")[:3, 0]
    c, s = math.cos(g), math.sin(g)
    ux = np.array([c * ex[0] + s * ex[1], -(-s * ex[0] + c * ex[1])]); ux /= np.linalg.norm(ux)
    return ux, np.array([-ux[1], ux[0]])

def exigir(cond, motivo):  # no assert: python -O se los salta
    if not cond:
        sys.exit("NO ME MUEVO: " + motivo)

def altura_min_tramo(desde, hasta):
    """Altura mínima (cm sobre la mesa) de la punta a lo largo de un tramo interpolado en articulaciones (ángulos de motor)."""
    return min(kin.forward_kinematics(desde + (hasta - desde) * t + OFF)[2, 3] * 100 - T["z_mesa_cm"] for t in np.linspace(0, 1, 21))

def mover(robot, desde, hasta, pinza, vel=VEL):
    pasos = max(int(np.abs(hasta - desde).max() / vel * 50), 1)
    for k in range(1, pasos + 1):
        q = desde + (hasta - desde) * k / pasos
        robot.send_action({**{f"{a}.pos": float(v) for a, v in zip(ARTIC, q)}, "gripper.pos": pinza})
        time.sleep(1 / 50)

def mover_pinza(robot, q, desde, hasta):
    for k in range(1, 51):  # 1 s, en pasos pequeños (max_relative_target recorta los saltos)
        robot.send_action({**{f"{a}.pos": float(v) for a, v in zip(ARTIC, q)}, "gripper.pos": desde + (hasta - desde) * k / 50})
        time.sleep(1 / 50)

if __name__ == "__main__":
    bajar = next((float(a.split("=")[1]) for a in sys.argv if a.startswith("--bajar=")), None)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; simular = "--simular" in sys.argv
    raros = [a for a in sys.argv[1:] if a.startswith("--") and a != "--simular" and not a.startswith("--bajar=")]
    exigir(not raros, f"opción desconocida {raros} (¿--simular mal escrito? no me arriesgo a mover el robot)")
    zonas = {k: v["centro_cm"] for k, v in tap["zonas"].items()} | {"cruz": [8.0, 5.25]}
    if args and args[0] in zonas:
        (x, y), h = zonas[args[0]], float(args[1]) if len(args) > 1 else 8.0
    else:
        x, y, h = float(args[0]), float(args[1]), float(args[2]) if len(args) > 2 else 8.0
    agarre = np.array(AGARRES[args[0]]) + OFF if bajar is not None and args[0] in AGARRES else None
    if agarre is not None:   # arriba y la bajada, en vertical sobre la punta de la postura grabada y con su giro de muñeca
        pa = kin.forward_kinematics(agarre)[:3, 3] * 100
        c, s_ = math.cos(g), math.sin(g); dx, dy = pa[0] - T["tx_cm"], pa[1] - T["ty_cm"]
        x, y = round(c * dx + s_ * dy, 2), round(s_ * dx - c * dy, 2)   # inversa de tapete_a_robot
        bajar = round(pa[2] - T["z_mesa_cm"], 2)
        dx_, dy_ = AJUSTE_AGARRE.get(args[0], (0, 0))
        if dx_ or dy_:   # misma postura, desplazada un poco: se recalcula partiendo de la grabada
            x, y = round(x + dx_, 2), round(y + dy_, 2)
            qa, ea, _ = resolver(tapete_a_robot(x, y, bajar), agarre[4], q0=agarre)
            exigir(ea < ERROR_MAX and np.abs(qa - agarre).max() < 5, "el ajuste aleja demasiado de la postura grabada")
            agarre = qa
        print(f"Zona {args[0]}: postura de agarre grabada (motores {AGARRES[args[0]]}), punta en ({x}, {y}) del tapete")
    p = tapete_a_robot(x, y, h)
    roll = agarre[4] if agarre is not None else 0.0
    q, e, inc = resolver(p, roll)
    motor = q - OFF
    print(f"Tapete ({x}, {y}) cm, {h} cm sobre la mesa -> robot ({p[0]:.1f}, {p[1]:.1f}, {p[2]:.1f}) cm, a {math.hypot(p[0], p[1]):.1f} cm de la base")
    print(f"Error del cálculo {e * 10:.1f} mm, pinza inclinada {inc:.0f}°. Motores (°): " + " ".join(f"{a}={v:.1f}" for a, v in zip(ARTIC[:4], motor)))
    exigir(e < ERROR_MAX, "No llega a ese punto: no me muevo.")
    exigir(h >= 5, "La aproximación va por encima de 5 cm; para bajar, usa --bajar=H.")
    camino = []  # bajada en vertical cada 0,5 cm, comprobando que no salta de postura entre puntos
    if bajar is not None:
        exigir(agarre is not None or bajar >= H_MIN, f"No bajo de {H_MIN} cm sobre la mesa.")
        prev = q
        for hh in np.arange(h - 0.5, bajar + 0.25, -0.5).tolist() + [bajar]:
            qq, ee, ii = resolver(tapete_a_robot(x, y, hh), roll, q0=prev)
            exigir(ee < ERROR_MAX and np.abs(qq[:4] - prev[:4]).max() < 10, f"Bajada no segura a {hh:.1f} cm (error {ee*10:.1f} mm)")
            camino.append(qq - OFF); prev = qq
        if agarre is not None:   # el último punto, exactamente la postura grabada
            # misma punta, otra inclinación: el último tramo es un paso suave en ángulos; se comprueba que la punta no baja
            exigir(np.abs(agarre - prev).max() < 10, f"la bajada no acaba cerca de la postura grabada ({np.round(agarre - prev, 1)}°)")
            zs = [kin.forward_kinematics(prev + t * (agarre - prev))[2, 3] * 100 - T["z_mesa_cm"] for t in np.linspace(0, 1, 11)]
            exigir(min(zs) > bajar - 0.3, f"el último tramo hasta la postura grabada baja la punta a {min(zs):.1f} cm")
            camino[-1] = agarre - OFF
        exigir(ii <= INCLINACION_MAX, f"abajo la pinza va inclinada {ii:.0f}° (máx. {INCLINACION_MAX}°): zona demasiado lejos")
        print(f"Bajada hasta {bajar} cm: {len(camino)} puntos, pinza inclinada {ii:.0f}° abajo. Motores abajo (°): {np.round(camino[-1][:4], 1)}")
    if simular:
        sys.exit()
    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
    robot = SO101Follower(SO101FollowerConfig(port=F, id="bravo_follower", cameras={}, max_relative_target=5.0,
                                              disable_torque_on_disconnect=False))  # la fuerza se quita a mano, solo en reposo:
    # si no, un error o un Ctrl+C a medias (o el cierre de Python, que desconecta solo) lo soltaría y caería
    robot.connect(calibrate=False)
    obs = robot.get_observation()
    inicio = np.array([obs[f"{a}.pos"] for a in ARTIC]); pinza = obs["gripper.pos"]
    destino = motor  # wrist_roll el del cálculo (0, o el de la postura de agarre grabada)
    hecho = []  # puntos de la bajada ya alcanzados: al salir, se sube por ellos en vertical
    hmin, h0 = altura_min_tramo(inicio, destino), altura_min_tramo(inicio, inicio)
    # el reposo puede estar casi en la mesa: lo que no se permite es bajar por debajo de donde ya está (ni de H_MIN)
    if hmin < min(H_MIN, h0) - 0.5:
        robot.bus.disable_torque(); robot.disconnect()   # aún no se ha movido: se suelta donde estaba
        exigir(False, f"el tramo desde la postura actual baja a {hmin:.1f} cm de la mesa (sale de {h0:.1f}); súbelo antes con el maestro")
    try:
        try:
            input(f"Postura actual (°): {np.round(inicio, 1)}\nIrá a {VEL}°/s. Enter para mover (Ctrl+C para cancelar)... ")
            mover(robot, inicio, destino, pinza)
            if camino:
                mover_pinza(robot, destino, pinza, PINZA_ABIERTA)  # abre la pinza arriba
                hecho.append(destino)
                for a, b in zip([destino] + camino[:-1], camino):
                    mover(robot, a, b, PINZA_ABIERTA, vel=VEL_BAJADA); hecho.append(b)
                input("Abajo. Enter para CERRAR la pinza y levantar el cubo (Ctrl+C: sube sin cerrar y vuelve)... ")
                mover_pinza(robot, camino[-1], PINZA_ABIERTA, PINZA_CERRADA)
                while len(hecho) > 1:   # sube en vertical por los mismos puntos, quitándolos: si se corta, la vuelta sigue desde ahí
                    mover(robot, hecho[-1], hecho[-2], PINZA_CERRADA, vel=VEL_BAJADA); hecho.pop()
                input("Arriba con el cubo. Enter para dejarlo donde estaba... ")
                for a, b in zip([destino] + camino[:-1], camino):
                    mover(robot, a, b, PINZA_CERRADA, vel=VEL_BAJADA); hecho.append(b)
                mover_pinza(robot, camino[-1], PINZA_CERRADA, PINZA_ABIERTA)
            else:
                input("Ha llegado. Mira si la punta está encima del punto. Enter para volver a la postura de partida... ")
        except KeyboardInterrupt:
            print("\nParado. Enter para volver a la postura de partida...")
            input()
        # la vuelta
        obs = robot.get_observation()
        actual = np.array([obs[f"{a}.pos"] for a in ARTIC]); g_actual = obs["gripper.pos"]
        if hecho:  # si ha empezado a bajar (también tras Ctrl+C), primero sube en vertical por los puntos ya recorridos
            for b in hecho[::-1]:
                mover(robot, actual, b, g_actual, vel=VEL_BAJADA); actual = b
        mover_pinza(robot, actual, g_actual, pinza)  # la deja como estaba, poco a poco
        mover(robot, actual, inicio, pinza)
    except (KeyboardInterrupt, Exception) as ex:  # Ctrl+C en la vuelta o en «Enter para volver», o error de comunicación
        sys.exit(f"\nParado ({type(ex).__name__}): el brazo se queda quieto CON fuerza. Para moverlo, SUJÉTALO con la mano:"
                 " al volver a conectar (este script u otro) se afloja un momento.")
    robot.bus.disable_torque()   # solo aquí, ya en la postura de partida
    time.sleep(0.5)
    robot.disconnect()
