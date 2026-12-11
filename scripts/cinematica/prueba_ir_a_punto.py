"""Prueba de ir_a_punto.py con un robot FALSO (no toca el hardware). Zonas azul y roja con --bajar=1.5, desde la postura
de reposo real, interrumpiendo de todas las formas: Ctrl+C en cada momento del movimiento, Ctrl+C en cada «Enter» y error
de comunicación. Comprueba en cada caso:
  - ningún salto de más de 1° entre órdenes y nunca por debajo de H_MIN;
  - tras cortar en la bajada, sube en vertical (sin girar la base) hasta la altura de aproximación;
  - la fuerza solo se quita en la postura de partida; si se para a medias, el brazo se queda con fuerza.
Uso: python prueba_ir_a_punto.py   (lo lanza scripts/revisar.sh)
"""
import builtins, json, os, runpy, sys, time, types
import numpy as np
from lerobot.model.kinematics import RobotKinematics

AQUI = os.path.dirname(os.path.abspath(__file__))
ART = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
REPOSO = [13.1, -101.7, 96.5, 53.2, 7.1]   # postura de reposo real del seguidor (motor, °), leída con ver_punta.py
cal = json.load(open(os.path.join(AQUI, "..", "..", "calibracion", "robot_tapete.json")))
OFF = np.array([cal["desfase_grados"][a] for a in ART])
kin = RobotKinematics(os.path.expanduser("~/so101_urdf_src/repo/Simulation/SO101/so101_new_calib.urdf"),
                      target_frame_name="gripper_frame_link", joint_names=ART)
altura = lambda q: kin.forward_kinematics(np.array(q[:5]) + OFF)[2, 3] * 100 - cal["tapete_a_robot"]["z_mesa_cm"]
AGARRES = runpy.run_path(os.path.join(AQUI, "ir_a_punto.py"))["AGARRES"]   # las posturas grabadas del propio script

class Corte(Exception): pass

class RobotFalso:
    def __init__(self, cfg, plan):
        self.cfg, self.plan = cfg, plan
        self.q = {**{f"{a}.pos": float(v) for a, v in zip(ART, REPOSO)}, "gripper.pos": 2.0}
        self.log, self.suelto_en = [list(REPOSO) + [2.0]], None   # la postura de partida cuenta: un salto desde ella también
        self.bus = types.SimpleNamespace(disable_torque=lambda *a, **k: self.soltar())
    def soltar(self):
        if self.suelto_en is None: self.suelto_en = [self.q[f"{k}.pos"] for k in ART]
    def connect(self, calibrate=False): pass
    def disconnect(self):
        if self.cfg.get("disable_torque_on_disconnect", True): self.soltar()   # lo que hace LeRobot por defecto
    def get_observation(self): return dict(self.q)
    def send_action(self, a):
        self.log.append([a[f"{k}.pos"] for k in ART + ["gripper"]]); self.q = dict(a)
        if len(self.log) == self.plan.get("orden"):
            raise ConnectionError("simulado") if self.plan.get("error") else KeyboardInterrupt

def ejecutar(zona, plan):
    r = {}
    mod = types.ModuleType("lerobot.robots.so_follower")
    mod.SO101Follower = lambda cfg: r.setdefault("robot", RobotFalso(cfg, plan)); mod.SO101FollowerConfig = lambda **k: k
    sys.modules["lerobot.robots.so_follower"] = mod
    entradas = [0]
    def entrada(*a):
        entradas[0] += 1
        if entradas[0] == plan.get("input"): raise KeyboardInterrupt
        return ""
    sys.argv = ["ir_a_punto.py", zona, "--bajar=1.5"]
    dormir, original = time.sleep, builtins.input
    time.sleep, builtins.input = (lambda s: None), entrada
    parado = False
    try:
        runpy.run_path(os.path.join(AQUI, "ir_a_punto.py"), run_name="__main__")
    except SystemExit:
        parado = True
    finally:
        time.sleep, builtins.input = dormir, original
    rob = r["robot"]
    if rob.suelto_en is None and not parado: rob.disconnect()   # fin del proceso: Robot.__del__ desconecta
    if parado: rob.disconnect()
    return np.array(rob.log), parado, rob.suelto_en

def rechaza(*args):   # --simular: comprobar que se niega
    sys.argv = ["ir_a_punto.py", *args, "--simular"]
    try:
        runpy.run_path(os.path.join(AQUI, "ir_a_punto.py"), run_name="__main__")
    except SystemExit as e:
        return bool(e.code)   # sys.exit("motivo") = negarse; sys.exit() = simulación correcta
    return False

assert rechaza("verde", "--bajar=1.5"), "baja en una zona sin postura de agarre grabada (los dedos caerían sobre el cubo)"
assert rechaza("azul", "3"), "aproximación por debajo de 5 cm sin negarse"
assert rechaza("-8", "10.5", "8", "--bajar=1.5"), "baja en un punto sin postura de agarre grabada"
assert rechaza("azul", "--simulr"), "opción mal escrita sin negarse"
assert not rechaza("azul", "--bajar=1.5"), "la zona azul debería poder simularse"

casos = 0
for zona in AGARRES:
    q0, parado, suelto = ejecutar(zona, {})
    total = len(q0) - 1
    assert total > 100 and not parado, f"{zona}: el recorrido normal no se hace ({total} órdenes)"
    planes = [{}] + [{"orden": int(total * f)} for f in (0.1, 0.3, 0.45, 0.6, 0.8, 0.95)] + \
             [{"input": 1}, {"input": 2}, {"input": 3}, {"orden": int(total * 0.45), "input": 2}] + [{"orden": int(total * f), "error": True} for f in (0.3, 0.45, 0.8)]
    for plan in planes:
        q, parado, suelto = ejecutar(zona, plan)
        caso = f"{zona} {plan or 'normal'}"
        assert len(q) > 1 or plan.get("input") == 1, f"{caso}: no se movió"
        if len(q) > 1:
            assert np.abs(np.diff(q, axis=0)).max() < 1.0, f"{caso}: salto de más de 1° entre órdenes"
            alt = np.array([altura(x) for x in q])
            suelo = altura(np.array(AGARRES[zona])) if zona in AGARRES else 1.5   # zona con postura grabada: baja hasta ella
            assert alt.min() >= suelo - 0.15, f"{caso}: baja a {alt.min():.2f} cm"
            if zona in AGARRES and not plan:
                assert np.allclose(q[np.argmin(alt)][:5], AGARRES[zona], atol=2), f"{caso}: no llega a la postura grabada (± el ajuste de mm)"
            c = plan.get("orden")
            if c and not plan.get("error") and alt[c - 1] < 7.5 and c < len(q):   # cortado en la bajada (Ctrl+C)
                sube = q[c:][np.argmax(alt[c:] >= 7.5)] if (alt[c:] >= 7.5).any() else None
                assert sube is not None, f"{caso}: tras cortar abajo no vuelve a subir"
                tramo = q[c:c + np.argmax(alt[c:] >= 7.5)]
                assert np.abs(tramo[:, 0] - q[c - 1, 0]).max() < 0.5, f"{caso}: gira la base antes de subir (no sube en vertical)"
        if parado:
            assert suelto is None, f"{caso}: se paró a medias y SOLTÓ el brazo (caería)"
        else:
            assert suelto is not None and np.allclose(suelto, REPOSO, atol=0.01), f"{caso}: quitó la fuerza fuera de la postura de partida"
        casos += 1
print(f"prueba_ir_a_punto: TODO OK ({casos} casos)")
