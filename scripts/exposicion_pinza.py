# Fija la exposición manual de la cámara de la pinza (puerto USB 2 del portátil). Se pierde al desenchufarla: volver a ejecutar.
import cv2, sys, os
exp = int(sys.argv[1]) if len(sys.argv) > 1 else 80
c = cv2.VideoCapture(os.path.realpath("/dev/v4l/by-path/pci-0000:00:14.0-usb-0:2:1.0-video-index0"), cv2.CAP_V4L2)
c.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1); c.set(cv2.CAP_PROP_EXPOSURE, exp); c.read(); c.release()
print("exposición pinza =", exp)
