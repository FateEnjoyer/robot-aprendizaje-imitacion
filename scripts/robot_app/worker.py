"""Proceso de trabajo de la app: ejecuta lerobot-record (modo rec) o lerobot-teleoperate (modo practice)
publicando fotogramas y estado en /dev/shm/robot_app y aceptando órdenes desde el archivo cmd."""
import json, os, re, sys, threading, time
import cv2

SHM = "/dev/shm/robot_app"
os.makedirs(SHM, exist_ok=True)
mode, args = sys.argv[1], sys.argv[2:]
total = next((int(a.split("=", 1)[1]) for a in args if a.startswith("--dataset.num_episodes=")), None)
state = {"mode": mode, "phase": "conectando", "episode": None, "total": total, "done": 0, "t": time.time()}


def write_atomic(path, data, binary=False):
    tmp = path + ".tmp"
    with open(tmp, "wb" if binary else "w") as f:
        f.write(data)
    os.replace(tmp, path)


def save_state(**kw):
    state.update(kw)
    write_atomic(f"{SHM}/status.json", json.dumps(state))


save_state()

# --- fotogramas: se publican a ~12 fps desde la observación del follower ---
from lerobot.robots.so_follower.so_follower import SOFollower

_orig_obs = SOFollower.get_observation
_last = [0.0]


def get_observation(self):
    obs = _orig_obs(self)
    now = time.time()
    if now - _last[0] > 0.08:
        _last[0] = now
        for cam in ("pinza", "arriba"):
            img = obs.get(cam)
            if img is not None:
                ok, buf = cv2.imencode(".jpg", cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 75])
                if ok:
                    write_atomic(f"{SHM}/{cam}.jpg", buf.tobytes(), binary=True)
    if state["phase"] == "conectando":
        save_state(phase="practicando" if mode == "practice" else state["phase"], t=time.time())
    return obs


SOFollower.get_observation = get_observation

if mode == "rec":
    import lerobot.scripts.lerobot_record as mod

    def log_say(text, play_sounds=True, blocking=False):
        m = re.match(r"Recording episode (\d+)", text)
        if m:
            if EVENTOS:  # un «Siguiente» pulsado mientras se guardaba el anterior no debe cortar este episodio a 0 fotogramas
                EVENTOS[0]["exit_early"] = EVENTOS[0]["rerecord_episode"] = False
            PRIMERO.append(int(m.group(1)))   # al continuar un dataset, el índice es global: contar desde el primero de esta sesión
            save_state(phase="grabando", episode=int(m.group(1)) - PRIMERO[0] + 1, t=time.time())
        elif text.startswith("Reset"):
            save_state(phase="recolocar", done=state["done"] + 1, t=time.time())
        elif text.startswith("Re-record"):
            save_state(phase="repetir", done=max(0, state["done"] - 1), t=time.time())
        elif text.startswith("Stop"):
            save_state(phase="guardando", t=time.time())
        print(text, flush=True)

    PRIMERO = []
    EVENTOS = []   # el dict de eventos de LeRobot (el teclado también escribe en él)
    mod.log_say = log_say
    _orig_listener = mod.init_keyboard_listener

    def init_keyboard_listener():
        listener, events = _orig_listener()  # las flechas y Esc del teclado siguen funcionando
        EVENTOS.append(events)
        cmd_path = f"{SHM}/cmd"
        open(cmd_path, "a").close()   # sin vaciar: un «Parar» pulsado mientras conectaba sigue valiendo

        def watch():
            pos = 0
            while True:
                time.sleep(0.1)
                with open(cmd_path) as f:
                    f.seek(pos)
                    lines = f.read().split()
                    pos = f.tell()
                for c in lines:
                    if c == "next":
                        events["exit_early"] = True
                    elif c == "redo":
                        events["rerecord_episode"] = True
                        events["exit_early"] = True
                    elif c == "stop":
                        events["stop_recording"] = True
                        events["exit_early"] = True

        threading.Thread(target=watch, daemon=True).start()
        return listener, events

    mod.init_keyboard_listener = init_keyboard_listener
    sys.argv = ["lerobot-record"] + args
else:
    import lerobot.scripts.lerobot_teleoperate as mod

    sys.argv = ["lerobot-teleoperate"] + args

try:
    mod.main()
    save_state(phase="terminado", t=time.time())
except KeyboardInterrupt:
    save_state(phase="terminado", t=time.time())
except Exception as e:
    save_state(phase="error", error=str(e)[:300], t=time.time())
    raise
