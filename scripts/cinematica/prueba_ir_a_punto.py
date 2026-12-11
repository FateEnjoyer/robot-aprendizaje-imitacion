"""Prueba de ir_a_punto.py con un robot FALSO (no toca el hardware): zona azul con --bajar=1.5, cortando con Ctrl+C
en varios momentos. Comprueba: ningún paso > 1° por orden, nunca por debajo de H_MIN, tras un corte nunca baja más
de donde estaba, y siempre acaba en la postura de partida. Uso: python prueba_ir_a_punto.py  (lo lanza scripts/revisar.sh)
"""
import builtins, json, os, runpy, sys, time, types
import numpy as np
from lerobot.model.kinematics import RobotKinematics

AQUI = os.path.dirname(os.path.abspath(__file__))
ART = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
INICIO = [0, -40, 50, 60, 20]
cal = json.load(open(os.path.join(AQUI, "..", "..", "calibracion", "robot_tapete.json")))
OFF = np.array([cal["desfase_grados"][a] for a in ART])
kin = RobotKinematics(os.path.expanduser("~/so101_urdf_src/repo/Simulation/SO101/so101_new_calib.urdf"),
                      target_frame_name="gripper_frame_link", joint_names=ART)
altura = lambda q: kin.forward_kinematics(np.array(q[:5]) + OFF)[2, 3] * 100 - cal["tapete_a_robot"]["z_mesa_cm"]

class RobotFalso:
    def __init__(self, cortar): self.q = {**{f"{a}.pos": float(v) for a, v in zip(ART, INICIO)}, "gripper.pos": 2.0}; self.log = []; self.cortar = cortar
    def connect(self, calibrate=False): pass
    def disconnect(self): pass
    def get_observation(self): return dict(self.q)
    def send_action(self, a):
        self.log.append([a[f"{k}.pos"] for k in ART + ["gripper"]]); self.q = dict(a)
        if len(self.log) == self.cortar: raise KeyboardInterrupt

def ejecutar(cortar):
    robot = {}
    mod = types.ModuleType("lerobot.robots.so_follower")
    mod.SO101Follower = lambda cfg: robot.setdefault("r", RobotFalso(cortar)); mod.SO101FollowerConfig = lambda **k: k
    sys.modules["lerobot.robots.so_follower"] = mod
    sys.argv = ["ir_a_punto.py", "azul", "--bajar=1.5"]
    dormir, entrada = time.sleep, builtins.input
    time.sleep, builtins.input = (lambda s: None), (lambda *a: "")
    parado = False
    try:
        runpy.run_path(os.path.join(AQUI, "ir_a_punto.py"), run_name="__main__")
    except SystemExit:
        parado = True   # Ctrl+C durante la vuelta: debe quedarse quieto
    finally:
        time.sleep, builtins.input = dormir, entrada
    return np.array(robot["r"].log), parado

total = len(ejecutar(0)[0])
for cortar in [0] + [int(total * f) for f in (0.1, 0.3, 0.45, 0.6, 0.8, 0.95)]:
    q, parado = ejecutar(cortar)
    if parado:   # el corte cayó en la vuelta: no manda ni una orden más
        assert len(q) == cortar, f"corte {cortar}: siguió moviéndose tras el segundo Ctrl+C"
        print(f"OK corte en orden {cortar}: en la vuelta, se queda quieto"); continue
    alturas = np.array([altura(x) for x in q[::5]])
    assert np.abs(np.diff(q, axis=0)).max() < 1.0, f"corte {cortar}: salto de más de 1° entre órdenes"
    assert alturas.min() >= 1.5 - 0.15, f"corte {cortar}: baja a {alturas.min():.2f} cm"
    assert np.allclose(q[-1][:5], INICIO, atol=0.01) and abs(q[-1][5] - 2.0) < 0.01, f"corte {cortar}: no vuelve a la postura de partida"
    if cortar:
        c = cortar // 5; h_corte = alturas[min(c, len(alturas) - 1)]
        # tras el corte solo puede bajar al volver al reposo (INICIO), nunca por debajo del corte y del reposo a la vez
        assert alturas[c:].min() >= min(h_corte, altura(INICIO)) - 0.3, f"corte {cortar}: baja tras el corte"
    print(f"OK corte en orden {cortar or '—'}: {len(q)} órdenes, altura mínima {alturas.min():.1f} cm")
print("prueba_ir_a_punto: TODO OK")
