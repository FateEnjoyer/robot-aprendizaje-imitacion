#!/bin/bash
# Prueba pi0.5 en el robot (autónomo, sin grabar): el modelo corre en el GX10 y este portátil mueve el brazo. Ctrl+C para parar.
# Antes, en el GX10:  wget -qO- 192.168.1.60:8000/c|bash   (servidor_pi05.yaml; dejarlo abierto). Cable directo: nmcli con up gx10-directo
# Panel para dar órdenes sin relanzar (panel_ordenes.py):  bash ~/probar_pi05.sh panel
# Uso: bash ~/probar_pi05.sh red|blue|green|yellow [segundos, 0 = sin límite] [IP del GX10: 10.0.0.2 por cable (defecto), 192.168.1.21 por wifi]
source ~/robots_comun.sh
COLOR=$1; SEG=${2:-0}; IP=${3:-10.0.0.2}
case "$COLOR" in red|blue|green|yellow|panel) ;; *) echo "Uso: bash ~/probar_pi05.sh panel|red|blue|green|yellow [segundos] [IP del GX10]"; exit 1;; esac
[[ $IP = 10.* ]] && IMG=raw || IMG=jpeg   # por cable, sin comprimir; por wifi así tardaba más de 5 s y en jpeg, 0,3 s
OPC=(--strategy.type=base --inference.type=remote --inference.endpoint=tcp/$IP:7447
  --inference.deployment=pi05_colores --inference.semantics=so101-grados-pinza-porcentaje --inference.mode=chunk --inference.encoding=$IMG
  --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS"
  --rename_map='{"observation.images.arriba": "observation.images.base_0_rgb", "observation.images.pinza": "observation.images.left_wrist_0_rgb"}'
  --duration=$SEG --fps=30 --interpolation_multiplier=2)
if [ "$COLOR" = panel ]; then exec python ~/panel_ordenes.py lerobot-rollout "${OPC[@]}" --task=panel --interactive=true --play_sounds=false; fi
ORDEN="Pick up the $COLOR cube and place it in the $COLOR square"   # la frase exacta del dataset
echo "Orden: $ORDEN"
echo "El robot se movera SOLO durante $SEG s (0 = sin limite)."
read -p "Pulsa Enter para empezar (Ctrl+C para parar en cualquier momento)..."
trap : INT   # Ctrl+C para el robot, pero no este script: luego pregunta el resultado
lerobot-rollout "${OPC[@]}" --task="\"$ORDEN\"" 2>&1 | tee -ia ~/probar_pi05.log   # -i: Ctrl+C para el robot, no el registro
R=${PIPESTATUS[0]}
trap - INT
case $R in 0|130) ;; *) echo "lerobot-rollout falló (código $R): no se apunta resultado. Mira ~/probar_pi05.log"; exit 1;; esac
read -p "¿Cogio algun cubo? (s/n) " A; read -p "¿Era el del color pedido y acabo en su recuadro? (s/n) " B
echo "$(date +%F_%T),pi05_colores/008000,$COLOR,$A,$B" >> ~/resultados_smolvla.csv   # mismo archivo que SmolVLA, para comparar
