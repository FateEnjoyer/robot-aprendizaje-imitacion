# Variables comunes de los SO-101 (se carga desde los otros scripts)
source ~/miniforge3/etc/profile.d/conda.sh && conda activate lerobot
F=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B3E090058-if00
L=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B91031192-if00
# Cámaras por PUERTO USB del portátil (no por número, que cambia al reconectar): pinza=puerto 2, arriba=puerto 4
PINZA=$(readlink -f /dev/v4l/by-path/pci-0000:00:14.0-usb-0:2:1.0-video-index0)
ARRIBA=$(readlink -f /dev/v4l/by-path/pci-0000:00:14.0-usb-0:4:1.0-video-index0)
CAMS="{ pinza: {type: opencv, index_or_path: $PINZA, width: 640, height: 480, fps: 30, fourcc: MJPG}, arriba: {type: opencv, index_or_path: $ARRIBA, width: 640, height: 480, fps: 30, fourcc: MJPG} }"
TAREA="Coge el bloque rojo y dejalo en el recuadro rojo"
pkill -x gst-launch-1.0 2>/dev/null   # cierra vistas en vivo que ocupen las camaras
python ~/exposicion_pinza.py 80
