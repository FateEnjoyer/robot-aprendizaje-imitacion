"""A1 · Detectar cubos por color en la cámara de arriba (OpenCV, HSV).
Uso: python detectar_cubos.py imagen.jpg [salida.jpg]   -> imprime color, centro (px) y ángulo de cada cubo
"""
import sys, cv2, numpy as np

# Rangos HSV de OpenCV (H 0-179, S y V 0-255). Ajustar si cambia la luz.
# Saturación mínima baja (40-60): la cámara de arriba sobreexpone la cara superior y la deja casi blanca.
COLORES = {
    "rojo":     [((0, 60, 120), (10, 255, 255)), ((170, 60, 120), (179, 255, 255))],
    "amarillo": [((18, 50, 120), (35, 255, 255))],
    "verde":    [((40, 50, 60), (85, 255, 255))],
    "azul":     [((88, 80, 80), (110, 255, 255))],   # medido: H ~97-101, muy saturado
    "morado":   [((112, 40, 80), (140, 255, 255))],  # medido: H ~121, poco saturado arriba
}
DIBUJO = {"rojo": (0, 0, 255), "amarillo": (0, 220, 255), "verde": (0, 200, 0), "azul": (255, 160, 0), "morado": (200, 0, 140)}
AREA_MIN = 400   # px: descarta manchas pequeñas (rayas de colores del tapete)
AREA_MAX = 4000  # px: un cubo de 2,5 cm ocupa ~1500-2500 px; más grande es otra cosa (el brazo naranja sale «rojo»)
ALARGADO_MAX = 1.8  # lado largo / lado corto: un cubo visto desde arriba es casi cuadrado
MACIZO_MIN = 0.8    # área del contorno / área de su envolvente convexa: el brazo tiene huecos y recortes

def detectar(img):
    hsv = cv2.cvtColor(cv2.GaussianBlur(img, (5, 5), 0), cv2.COLOR_BGR2HSV)
    cubos = []
    for nombre, rangos in COLORES.items():
        mask = sum(cv2.inRange(hsv, np.array(a), np.array(b)) for a, b in rangos).clip(0, 255).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        for c in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            area = cv2.contourArea(c)
            if not AREA_MIN <= area <= AREA_MAX:
                continue
            (cx, cy), (w, h), ang = cv2.minAreaRect(c)
            if max(w, h) / max(min(w, h), 1) > ALARGADO_MAX or area / max(cv2.contourArea(cv2.convexHull(c)), 1) < MACIZO_MIN:
                continue
            cubos.append({"color": nombre, "centro": (int(cx), int(cy)), "angulo": round(ang % 90, 1),
                          "area": int(cv2.contourArea(c)), "caja": cv2.boxPoints(((cx, cy), (w, h), ang)).astype(int)})
    return cubos

if __name__ == "__main__":
    img = cv2.imread(sys.argv[1])
    cubos = detectar(img)
    for k in cubos:
        print(f'{k["color"]:9s} centro={k["centro"]} angulo={k["angulo"]}° area={k["area"]}px')
        cv2.drawContours(img, [k["caja"]], 0, DIBUJO[k["color"]], 2)
        cv2.circle(img, k["centro"], 4, (255, 255, 255), -1)
        cv2.putText(img, k["color"], (k["centro"][0] - 25, k["centro"][1] - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
    if len(sys.argv) > 2:
        cv2.imwrite(sys.argv[2], img)
