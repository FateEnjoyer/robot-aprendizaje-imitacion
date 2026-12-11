"""App de robots SO-101: http://127.0.0.1:8765  (cámaras en vivo, ajustes, grabar/practicar)."""
import glob, json, os, re, signal, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
SHM = "/dev/shm/robot_app"
CONF = os.path.join(HERE, "config.json")
DATASETS = os.path.expanduser("~/datasets")
F = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B3E090058-if00"
L = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B91031192-if00"
# Cámaras por PUERTO USB del portátil (pinza=puerto 2, arriba=puerto 4); el número /dev/videoN cambia al reconectar
def cams():  # se resuelve en cada uso: si se reconectan, /dev/videoN cambia
    return {n: os.path.realpath(f"/dev/v4l/by-path/pci-0000:00:14.0-usb-0:{p}:1.0-video-index0") for n, p in (("pinza", 2), ("arriba", 4))}
DEFAULTS = {"dataset": "so101_bloque_rojo", "tarea": "Coge el bloque rojo y dejalo en el recuadro rojo",
            "episodios": 40, "duracion": 20, "recolocar_max": 600, "fps": 30, "exposicion": 80}
os.makedirs(SHM, exist_ok=True)


def load_conf():
    c = dict(DEFAULTS)
    if os.path.exists(CONF):
        c.update(json.load(open(CONF)))
    return c


# ---------- vista previa (cuando no hay grabación/práctica) ----------
class Preview:
    def __init__(self):
        self.frames, self.caps, self.on, self.lock = {}, {}, False, threading.Lock()

    def start(self):
        with self.lock:
            if self.on:
                return
            exp = load_conf()["exposicion"]
            for name, idx in cams().items():
                c = cv2.VideoCapture(idx, cv2.CAP_V4L2)
                c.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                c.set(3, 640); c.set(4, 480); c.set(cv2.CAP_PROP_FPS, 30)
                if name == "pinza":
                    c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1); c.set(cv2.CAP_PROP_EXPOSURE, exp)
                self.caps[name] = c
            self.on = True
            for name in self.caps:
                threading.Thread(target=self.loop, args=(name,), daemon=True).start()

    def loop(self, name):
        while self.on:
            c = self.caps.get(name)
            ok, img = c.read() if c else (False, None)
            if ok:
                ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 75])
                if ok:
                    self.frames[name] = buf.tobytes()
            else:
                time.sleep(0.2)

    def stop(self):
        with self.lock:
            if not self.on:
                return
            self.on = False
            time.sleep(0.3)
            for c in self.caps.values():
                c.release()
            self.caps, self.frames = {}, {}
            time.sleep(0.5)


preview = Preview()
job = {"proc": None, "mode": None, "log": None}
bloqueo = threading.Lock()   # un doble clic en Grabar no lanza dos trabajos


def running():
    p = job["proc"]
    return p is not None and p.poll() is None


def read_status():
    try:
        return json.load(open(f"{SHM}/status.json"))
    except Exception:
        return {}


def frame(name):
    if running():
        try:
            return open(f"{SHM}/{name}.jpg", "rb").read()
        except Exception:
            return None
    return preview.frames.get(name)


def datasets():
    out = []
    for info in sorted(glob.glob(f"{DATASETS}/*/meta/info.json")):
        try:
            d = json.load(open(info))
            out.append({"name": info.split("/")[-3], "episodes": d.get("total_episodes", 0)})
        except Exception:
            pass
    return out


def start(mode):
    if not bloqueo.acquire(blocking=False):
        return "Ya se está arrancando"
    try:
        if running():
            return "Ya hay algo en marcha"
        return _start(mode)
    except Exception as e:  # que no se quede sin vista previa
        preview.start(); return f"No se pudo arrancar: {e}"
    finally:
        bloqueo.release()


def _start(mode):
    c = load_conf()
    job["proc"] = None   # si no, el watchdog ve el trabajo anterior terminado y reabre las cámaras antes del Popen
    preview.stop()
    for f in glob.glob(f"{SHM}/*"):
        os.remove(f)
    CAMS = cams()
    subprocess.run([sys.executable, "-c",
                    f"import cv2;c=cv2.VideoCapture({CAMS['pinza']!r},cv2.CAP_V4L2);c.set(cv2.CAP_PROP_AUTO_EXPOSURE,1);"
                    f"c.set(cv2.CAP_PROP_EXPOSURE,{int(c['exposicion'])});c.read();c.release()"])
    cams = ("{ " + ", ".join(f"{n}: {{type: opencv, index_or_path: {i}, width: 640, height: 480, fps: {int(c['fps'])}, fourcc: MJPG}}"
                             for n, i in CAMS.items()) + " }")
    common = [f"--robot.type=so101_follower", f"--robot.port={F}", "--robot.id=bravo_follower", f"--robot.cameras={cams}",
              "--teleop.type=so101_leader", f"--teleop.port={L}", "--teleop.id=bravo_leader"]
    if mode == "rec":
        root = f"{DATASETS}/{c['dataset']}"
        args = common + [f"--dataset.repo_id=local/{c['dataset']}", f"--dataset.root={root}",
                         f"--dataset.single_task={json.dumps(c['tarea'], ensure_ascii=False)}", f"--dataset.num_episodes={int(c['episodios'])}",
                         f"--dataset.episode_time_s={c['duracion']}", f"--dataset.reset_time_s={c['recolocar_max']}",
                         f"--dataset.fps={int(c['fps'])}", "--dataset.push_to_hub=false", "--display_data=false",
                         "--play_sounds=false", f"--resume={'true' if os.path.isdir(root + '/meta') else 'false'}"]
    else:
        args = common + [f"--fps={int(c['fps'])}", "--display_data=false"]
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    log = os.path.join(HERE, "logs", time.strftime("%Y%m%d-%H%M%S") + f"-{mode}.log")
    job.update(mode=mode, log=log,
               proc=subprocess.Popen([sys.executable, os.path.join(HERE, "worker.py"), mode] + args,
                                     stdout=open(log, "w"), stderr=subprocess.STDOUT))
    return None


def command(cmd):
    if not running():
        return
    if job["mode"] == "practice":
        job["proc"].send_signal(signal.SIGINT)
    else:
        with open(f"{SHM}/cmd", "a") as f:
            f.write(cmd + "\n")


def watchdog():
    while True:  # vuelve a la vista previa cuando termina el trabajo
        time.sleep(1)
        if job["proc"] is not None and not running() and not preview.on:
            preview.start()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        if self.path == "/":
            return self.send(200, open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        if self.path.startswith("/stream/"):
            name = self.path.split("?")[0].split("/")[-1]
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f"); self.end_headers()
            try:
                visto = time.time()
                while time.time() - visto < 5:  # sin fotogramas 5 s: se corta (el navegador reconecta solo)
                    jpg = frame(name)
                    if jpg:
                        visto = time.time()
                        self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(jpg)).encode() + b"\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(0.08)
            except (BrokenPipeError, ConnectionResetError):
                return
        if self.path == "/api/state":
            tail = ""
            if job["log"] and os.path.exists(job["log"]):
                lines = [l for l in open(job["log"], errors="replace").read().splitlines() if l.strip() and "Svt[" not in l]
                tail = "\n".join(lines[-12:])
            return self.send(200, json.dumps({"running": running(), "mode": job["mode"], "status": read_status(),
                                              "conf": load_conf(), "datasets": datasets(), "log": tail,
                                              "exit": None if job["proc"] is None or running() else job["proc"].returncode}))
        self.send(404, "{}")

    def do_POST(self):
        if self.headers.get("Origin") not in (None, "http://127.0.0.1:8765"):  # otras webs no pueden mandar órdenes
            return self.send(403, "{}")
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n) or b"{}")
        if self.path == "/api/config":
            if running() or bloqueo.locked():
                return self.send(409, json.dumps({"error": "No se cambia la config con un trabajo en marcha"}))
            c = load_conf(); c.update({k: data[k] for k in DEFAULTS if k in data})
            if not re.fullmatch(r"[A-Za-z0-9_-]+", str(c["dataset"])) or not str(c["tarea"]).strip() or \
               not all(isinstance(c[k], (int, float)) and c[k] > 0 for k in ("episodios", "duracion", "recolocar_max", "fps", "exposicion")):
                return self.send(400, json.dumps({"error": "Config no válida (dataset solo letras, números, _ y -; números > 0)"}))
            with open(CONF + ".tmp", "w") as f:
                json.dump(c, f, indent=1, ensure_ascii=False)
            os.replace(CONF + ".tmp", CONF)
            if not running():
                preview.stop(); preview.start()
            return self.send(200, "{}")
        if self.path == "/api/start":
            err = start(data.get("mode", "rec"))
            return self.send(409 if err else 200, json.dumps({"error": err}))
        if self.path == "/api/cmd":
            command(data.get("cmd", ""))
            return self.send(200, "{}")
        self.send(404, "{}")


if __name__ == "__main__":
    preview.start()
    threading.Thread(target=watchdog, daemon=True).start()
    print("App de robots en http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
