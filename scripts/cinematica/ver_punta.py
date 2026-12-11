"""A3 · Cinemática directa: dónde está la punta de la pinza del seguidor, en cm.
Teleoperación normal (mueves el MAESTRO, el seguidor lo copia) y en pantalla sale la posición
X, Y, Z de la punta del seguidor calculada con el URDF. No se graba nada. Ctrl+C para salir.
Uso: python ver_punta.py
Ojo: sin el desfase del codo de calibracion/robot_tapete.json (es anterior); para posiciones calibradas, demo_calibracion.py.
"""
import os, sys, time
import numpy as np
from lerobot.model.kinematics import RobotKinematics
from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
from lerobot.teleoperators.so_leader import SO101Leader, SO101LeaderConfig

URDF = os.path.expanduser("~/so101_urdf_src/repo/Simulation/SO101/so101_new_calib.urdf")  # TheRobotStudio/SO-ARM100 (Apache-2.0)
F = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B3E090058-if00"
L = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B91031192-if00"
ARTIC = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]

kin = RobotKinematics(URDF, target_frame_name="gripper_frame_link", joint_names=ARTIC)
robot = SO101Follower(SO101FollowerConfig(port=F, id="bravo_follower", cameras={}))
lider = SO101Leader(SO101LeaderConfig(port=L, id="bravo_leader"))
robot.connect(calibrate=False); lider.connect(calibrate=False)
print("Mueve el MAESTRO. Posición de la punta del seguidor (cm, ejes del URDF: origen en la base del robot):\n")
try:
    t = 0
    while True:
        robot.send_action(lider.get_action())
        obs = robot.get_observation()
        q = np.array([obs[f"{a}.pos"] for a in ARTIC])
        T = kin.forward_kinematics(q)
        if time.time() - t > 0.2:
            x, y, z = T[:3, 3] * 100
            sys.stdout.write(f"\r X={x:7.1f}  Y={y:7.1f}  Z={z:7.1f} cm   | grados: " + " ".join(f"{v:6.1f}" for v in q) + "   ")
            sys.stdout.flush(); t = time.time()
            with open(os.path.expanduser("~/punta_actual.txt"), "w") as f:   # última lectura, para tomar nota desde fuera
                f.write(f"{time.strftime('%H:%M:%S')} X={x:.1f} Y={y:.1f} Z={z:.1f} grados=" + ",".join(f"{v:.1f}" for v in q) + "\n")
        time.sleep(1 / 30)
except KeyboardInterrupt:
    pass
finally:
    print(); robot.disconnect(); lider.disconnect()
