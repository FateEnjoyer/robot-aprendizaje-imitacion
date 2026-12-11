"""A1 · Visor en vivo de la detección de cubos (cámara de arriba) en el navegador.
Uso: python ver_deteccion.py [exposicion]   -> abrir http://127.0.0.1:8766   (Ctrl+C para cerrar)
  exposicion: manual (por defecto 30, la medida el 10-dic); 0 = automática.
"""
import atexit, os, signal, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import cv2
sys.path.insert(0, os.path.dirname(__file__))
from detectar_cubos import detectar, DIBUJO

CAM = os.path.realpath("/dev/v4l/by-path/pci-0000:00:14.0-usb-0:4:1.0-video-index0")  # arriba = puerto USB 4
EXP = int(sys.argv[1]) if len(sys.argv) > 1 else 30   # 30: medido 10-dic, sin caras quemadas; 0 = automática
EXP = None if EXP == 0 else EXP
ultimo = None
parar = threading.Event()
terminado = threading.Event()

def captura():
    global ultimo
    c = cv2.VideoCapture(CAM, cv2.CAP_V4L2)
    c.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG")); c.set(3, 640); c.set(4, 480)
    if EXP is not None:
        c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1); c.set(cv2.CAP_PROP_EXPOSURE, EXP)
    while not parar.is_set():
        ok, img = c.read()
        if not ok:
            time.sleep(0.05); continue
        for k in detectar(img):
            cv2.drawContours(img, [k["caja"]], 0, DIBUJO[k["color"]], 2)
            cv2.circle(img, k["centro"], 4, (255, 255, 255), -1)
            cv2.putText(img, f'{k["color"]} {k["angulo"]:.0f}deg', (k["centro"][0] - 35, k["centro"][1] - 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        cv2.putText(img, f'exposicion: {EXP if EXP is not None else "auto"}', (10, 470), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        ultimo = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()
    c.release(); terminado.set()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/":
            self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
            self.wfile.write(b'<html><body style="margin:0;background:#111"><img src="/video" style="width:100%"></body></html>')
            return
        self.send_response(200); self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f"); self.end_headers()
        try:
            while True:
                if ultimo:
                    self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + ultimo + b"\r\n")
                time.sleep(1 / 15)
        except (BrokenPipeError, ConnectionResetError):
            pass

def restaurar_auto():
    parar.set(); terminado.wait(3)   # soltar la cámara antes de reabrirla
    # La exposición manual se queda en la cámara al cerrar: ACT y SmolVLA se entrenaron con la de arriba en AUTOMÁTICO.
    c = cv2.VideoCapture(CAM, cv2.CAP_V4L2); c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 3); c.read(); c.release()
    print("Cámara de arriba devuelta a exposición automática.")
atexit.register(restaurar_auto)
for s in (signal.SIGTERM, signal.SIGHUP):   # SIGHUP = cerrar la terminal: también hay que devolver la exposición
    signal.signal(s, lambda *a: (_ for _ in ()).throw(KeyboardInterrupt))

threading.Thread(target=captura, daemon=True).start()
print("Visor en http://127.0.0.1:8766  (Ctrl+C para cerrar)")
try:
    ThreadingHTTPServer(("127.0.0.1", 8766), H).serve_forever()
except KeyboardInterrupt:
    pass
