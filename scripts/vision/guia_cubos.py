"""B3 · Guía para grabar el dataset de colores: sortea dónde va cada cubo y lo marca en la cámara de arriba.
La usa grabar_avisos.py con GUIA_CUBOS=1 (la cámara la tiene LeRobot, así que se reaprovechan sus imágenes).
Visor: http://127.0.0.1:8767  · círculo vacío = falta el cubo; relleno = cubo de ese color detectado en su sitio.
Prueba sin robot: python guia_cubos.py   (comprueba el sorteo)
"""
import random, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import cv2
from detectar_cubos import detectar, DIBUJO

COLORES = ["rojo", "azul", "verde", "amarillo"]
# Centros posibles (px, cámara de arriba 640x480): dentro del recuadro central del tapete con margen de medio cubo.
# shortcut: medido a ojo en la foto del 11-dic; si se mueve la cámara o el tapete, volver a medir.
X0, X1, Y0, Y1 = 222, 406, 124, 214
SEPARACION = 75   # px entre centros: un cubo mide ~45 px; deja hueco para la pinza
TOLERANCIA = 20   # px: cubo detectado a menos de esto del objetivo = bien colocado

def sortear(rng=random):
    while True:   # rechazo: con 4 cubos en este recuadro encuentra sitio en pocos intentos
        p = {c: (rng.randint(X0, X1), rng.randint(Y0, Y1)) for c in COLORES}
        v = list(p.values())
        if all((a[0]-b[0])**2 + (a[1]-b[1])**2 >= SEPARACION**2 for i, a in enumerate(v) for b in v[i+1:]):
            return p

class Guia:
    def __init__(self):
        self.objetivos, self.jpg, self.n, self.i = sortear(), None, 1, 0

    def nueva(self):
        self.objetivos, self.n = sortear(), self.n + 1

    def colocados(self, cubos):
        return {c for c, (x, y) in self.objetivos.items()
                if any(k["color"] == c and (k["centro"][0]-x)**2 + (k["centro"][1]-y)**2 <= TOLERANCIA**2 for k in cubos)}

    def ver(self, rgb):   # rgb: imagen de la cámara de arriba tal como la da LeRobot
        self.i += 1
        if self.i % 3: return   # 10 veces por segundo basta, y no frena el bucle de grabación a 30 Hz
        img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        bien = self.colocados(detectar(img))
        for c, (x, y) in self.objetivos.items():
            cv2.circle(img, (x, y), 22, DIBUJO[c], -1 if c in bien else 3)
            cv2.putText(img, c, (x - 25, y - 28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        cv2.putText(img, f"Disposicion {self.n}: {len(bien)}/4 colocados", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        self.jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()

    def servir(self, puerto=8767):
        guia = self
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                if self.path == "/":   # el vídeo dentro de una página (Chrome no muestra bien el stream suelto) y que se reconecte solo
                    self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
                    self.wfile.write(b'<html><head><title>Guia cubos</title></head><body style="margin:0;background:#111"><img id="v" src="/video" style="max-width:100%">'
                                     b'<script>const v=document.getElementById("v");v.onerror=()=>setTimeout(()=>v.src="/video?"+Date.now(),1000);'
                                     b'setInterval(()=>{if(!v.complete||v.naturalWidth===0)v.src="/video?"+Date.now()},5000)</script></body></html>')
                    return
                self.send_response(200); self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f"); self.end_headers()
                try:
                    while True:
                        if guia.jpg:
                            self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + guia.jpg + b"\r\n")
                        time.sleep(1 / 10)
                except (BrokenPipeError, ConnectionResetError):
                    pass
        threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", puerto), H).serve_forever, daemon=True).start()
        print(f"Guía de cubos en http://127.0.0.1:{puerto}", flush=True)

if __name__ == "__main__":
    rng = random.Random(0)
    for _ in range(1000):
        p = sortear(rng)
        assert all(X0 <= x <= X1 and Y0 <= y <= Y1 for x, y in p.values())
    print("sorteo OK:", p)
