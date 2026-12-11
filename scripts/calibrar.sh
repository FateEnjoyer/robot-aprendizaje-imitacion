#!/bin/bash
source ~/miniforge3/etc/profile.d/conda.sh && conda activate lerobot
F=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B3E090058-if00
L=/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B91031192-if00
echo "=== 1/2 FOLLOWER (bravo_follower) ==="
echo "OJO: al empezar se quita el par y el brazo cae. SUJETALO con la mano."
read -p "Pulsa Enter cuando lo tengas sujeto..."
lerobot-calibrate --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower || { echo "Fallo en follower"; read; exit 1; }
echo; echo "=== 2/2 LEADER (bravo_leader) ==="
read -p "Pulsa Enter para calibrar el leader..."
lerobot-calibrate --teleop.type=so101_leader --teleop.port=$L --teleop.id=bravo_leader || { echo "Fallo en leader"; read; exit 1; }
echo; echo "LISTO."; [ -f ~/.robots-bashrc ] && exec bash --rcfile ~/.robots-bashrc; exec bash   # terminal abierta (~/.robots-bashrc activa el entorno; no está en el repo)
