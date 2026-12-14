#!/bin/bash
# Prueba un modelo SmolVLA en el robot (autónomo, sin grabar). Ctrl+C para parar.
# Uso: bash ~/probar_smolvla.sh [carpeta_modelo] [segundos] ["orden"]
#   ej: bash ~/probar_smolvla.sh ~/modelos/smolvla_bloque_rojo/020000 0
#   ej: bash ~/probar_smolvla.sh ~/modelos/smolvla_bloque_rojo/020000 0 "Coge el bloque azul y dejalo en el recuadro rojo"
#   ej: bash ~/probar_smolvla.sh ~/modelos/smolvla_colores/020000 0 blue   (un color = la frase exacta del dataset de colores)
source ~/robots_comun.sh
M=${1:-~/modelos/smolvla_bloque_rojo/020000}
SEG=${2:-30}
ORDEN=${3:-$TAREA}   # por defecto, la misma frase que en el dataset. Se pasa entre comillas: LeRobot lee el valor como YAML
case "$ORDEN" in red|blue|green|yellow) ORDEN="Pick up the $ORDEN cube and place it in the $ORDEN square";; esac
[ -f "$M/pretrained_model/model.safetensors" ] || { echo "No encuentro el modelo en $M/pretrained_model"; exit 1; }
echo "Modelo: $M"; echo "Orden: $ORDEN"
echo "El robot se movera SOLO durante $SEG s (0 = sin limite)."
read -p "Pulsa Enter para empezar (Ctrl+C para parar en cualquier momento)..."
trap : INT   # Ctrl+C para el robot, pero no este script: luego pregunta el resultado
lerobot-rollout --strategy.type=base --policy.path="$M/pretrained_model" --policy.device=cuda --inference.type=rtc --inference.rtc.execution_horizon=20 \
  --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS" \
  --rename_map='{"observation.images.arriba": "observation.images.camera1", "observation.images.pinza": "observation.images.camera2"}' \
  --task="\"$ORDEN\"" --duration=$SEG --fps=30 --interpolation_multiplier=2 2>&1 | tee -ia ~/probar_smolvla.log   # -i: Ctrl+C para el robot, no el registro
R=${PIPESTATUS[0]}
trap - INT
# 0 = terminó; 130 = parado con Ctrl+C. Otro código = no llegó a moverse (cámara ocupada, etc.): no se apunta nada
case $R in 0|130) ;; *) echo "lerobot-rollout falló (código $R): no se apunta resultado. Mira ~/probar_smolvla.log"; exit 1;; esac
# Resultado, para comparar modelos: se apunta en ~/resultados_smolvla.csv
read -p "¿Cogio algun cubo? (s/n) " A; read -p "¿Era el del color pedido y acabo en su recuadro? (s/n) " B
echo "$(date +%F_%T),$(basename $(dirname $M))/$(basename $M),${3:-defecto},$A,$B" >> ~/resultados_smolvla.csv
