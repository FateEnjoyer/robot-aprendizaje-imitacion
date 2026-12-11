# Fija la exposición manual de la cámara de la pinza (puerto USB 2) y deja la de arriba (puerto 4) en AUTOMÁTICA, como se
# grabaron los datasets (un visor de visión puede haberla dejado en manual). Se pierde al desenchufar: volver a ejecutar.
import cv2, sys, os
exp = int(sys.argv[1]) if len(sys.argv) > 1 else 80
for puerto, auto in ((2, False), (4, True)):
    c = cv2.VideoCapture(os.path.realpath(f"/dev/v4l/by-path/pci-0000:00:14.0-usb-0:{puerto}:1.0-video-index0"), cv2.CAP_V4L2)
    if not c.isOpened():
        print(f"AVISO: no se abre la cámara del puerto {puerto}"); continue
    if auto:
        c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 3)
    else:
        c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1); c.set(cv2.CAP_PROP_EXPOSURE, exp)
    c.read(); c.release()
print("exposición pinza =", exp, "· arriba = automática")
