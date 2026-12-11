"""Demo de la calibración (A1 + A2 + A3): teleoperas con el MAESTRO y, en el navegador, la cámara de arriba
muestra los cubos detectados con su posición en cm y un punto blanco donde el ROBOT CALCULA que está su pinza
(proyectada sobre la mesa). Si la calibración es buena, el punto va pegado a la pinza real y, al ponerla
sobre un cubo, dice cuál es y a qué distancia.
Uso: python demo_calibracion.py   -> abrir http://127.0.0.1:8767   (Ctrl+C para cerrar)
"""
import json, math, os, signal, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import cv2, numpy as np
from lerobot.model.kinematics import RobotKinematics
from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
from lerobot.teleoperators.so_leader import SO101Leader, SO101LeaderConfig

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(RAIZ, "scripts", "vision"))
from detectar_cubos import detectar, DIBUJO

URDF = os.path.expanduser("~/so101_urdf_src/repo/Simulation/SO101/so101_new_calib.urdf")
F = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B3E090058-if00"
L = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B91031192-if00"
CAM = os.path.realpath("/dev/v4l/by-path/pci-0000:00:14.0-usb-0:4:1.0-video-index0")
ARTIC = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]
ALTO_CUBO = 2.5  # cm

tap = json.load(open(os.path.join(RAIZ, "calibracion", "tapete.json")))
cal = json.load(open(os.path.join(RAIZ, "calibracion", "robot_tapete.json")))
Hm = np.array(tap["homografia_px_a_cm"]); Hinv = np.linalg.inv(Hm)
OFF = np.array([cal["desfase_grados"][a] for a in ARTIC]); T = cal["tapete_a_robot"]
g = math.radians(T["giro_grados"])

def px_a_cm(p):
    v = Hm @ [p[0], p[1], 1]; return v[:2] / v[2]
def cm_a_px(c):
    v = Hinv @ [c[0], c[1], 1]; return (int(v[0] / v[2]), int(v[1] / v[2]))
def robot_a_tapete(x, y):
    dx, dy = x - T["tx_cm"], y - T["ty_cm"]
    return np.array([math.cos(g) * dx + math.sin(g) * dy, -(-math.sin(g) * dx + math.cos(g) * dy)])

punta = None  # (x_tapete, y_tapete, altura) en cm
ultimo = None
parar = threading.Event()

def captura():
    global ultimo
    c = cv2.VideoCapture(CAM, cv2.CAP_V4L2)
    c.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG")); c.set(3, 640); c.set(4, 480)
    c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1); c.set(cv2.CAP_PROP_EXPOSURE, 30)
    while not parar.is_set():
        ok, img = c.read()
        if not ok:
            time.sleep(0.05); continue
        cubos = []
        for k in detectar(img):
            cm = px_a_cm(k["centro"]); cubos.append((k["color"], cm))
            cv2.drawContours(img, [k["caja"]], 0, DIBUJO[k["color"]], 2)
            cv2.putText(img, f'{k["color"]} ({cm[0]:.1f}, {cm[1]:.1f}) cm', (k["centro"][0] - 60, k["centro"][1] - 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2)
        if punta is not None:
            p = cm_a_px(punta[:2])
            cv2.circle(img, p, 9, (255, 255, 255), 2); cv2.circle(img, p, 2, (255, 255, 255), -1)
            txt = f'pinza ({punta[0]:.1f}, {punta[1]:.1f}) cm, altura {punta[2]:.1f} cm'
            if cubos:
                col, cm = min(cubos, key=lambda t: np.hypot(*(t[1] - punta[:2])))
                d = np.hypot(*(cm - punta[:2]))
                if d < 4: txt += f'  ->  sobre el cubo {col.upper()} (a {d:.1f} cm)'
            cv2.rectangle(img, (0, 448), (640, 480), (0, 0, 0), -1)
            cv2.putText(img, txt, (8, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        ultimo = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()
    c.release()
    c = cv2.VideoCapture(CAM, cv2.CAP_V4L2); c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 3); c.read(); c.release()  # devolver a automático

class Hd(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write(b'<html><body style="margin:0;background:#111"><img src="/video" style="width:100%"></body></html>'); return
        self.send_response(200); self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f"); self.end_headers()
        try:
            while not parar.is_set():
                if ultimo: self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + ultimo + b"\r\n")
                time.sleep(1 / 15)
        except (BrokenPipeError, ConnectionResetError):
            pass

kin = RobotKinematics(URDF, target_frame_name="gripper_frame_link", joint_names=ARTIC)
robot = SO101Follower(SO101FollowerConfig(port=F, id="bravo_follower", cameras={}))
lider = SO101Leader(SO101LeaderConfig(port=L, id="bravo_leader"))
robot.connect(calibrate=False); lider.connect(calibrate=False)
hilo = threading.Thread(target=captura, daemon=True); hilo.start()
srv = ThreadingHTTPServer(("127.0.0.1", 8767), Hd); threading.Thread(target=srv.serve_forever, daemon=True).start()
signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(KeyboardInterrupt))
print("Abre http://127.0.0.1:8767 y mueve el MAESTRO. Ctrl+C para salir.")
try:
    while True:
        robot.send_action(lider.get_action())
        obs = robot.get_observation()
        q = np.array([obs[f"{a}.pos"] for a in ARTIC]) + OFF
        x, y, z = kin.forward_kinematics(q)[:3, 3] * 100
        punta = np.r_[robot_a_tapete(x, y), z - T["z_mesa_cm"]]
        time.sleep(1 / 30)
except KeyboardInterrupt:
    pass
finally:
    parar.set(); hilo.join(3); srv.shutdown()   # esperar a que devuelva la cámara a automático; robot.disconnect(); lider.disconnect()
    print("Cerrado (cámara de arriba devuelta a exposición automática).")
