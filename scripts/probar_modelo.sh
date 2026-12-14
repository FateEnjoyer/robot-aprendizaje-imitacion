#!/bin/bash
# Prueba un modelo entrenado en el robot (autónomo, sin grabar). Ctrl+C para parar.
# Uso: bash ~/probar_modelo.sh [paso] [segundos]     ej: bash ~/probar_modelo.sh final 30
PASO=${1:-final}; SEG=${2:-30}
source ~/robots_comun.sh
M=~/modelos/act_bloque_rojo/$PASO
if [ ! -f "$M/pretrained_model/model.safetensors" ]; then
  # en HF solo está el modelo final, en la raíz del repo
  [ "$PASO" = final ] || { echo "No está $M en local y en Hugging Face solo está el modelo final"; exit 1; }
  echo "Descargando el modelo final..."
  hf download Panchesco4/act_bloque_rojo --include "*.json" --include "*.safetensors" --local-dir "$M/pretrained_model" || exit 1
fi
echo "Coloca el bloque en el recuadro central. El robot se movera SOLO durante $SEG s (0 = sin limite)."
read -p "Pulsa Enter para empezar (Ctrl+C para parar en cualquier momento)..."
lerobot-rollout --strategy.type=base --policy.path="$M/pretrained_model" --policy.device=cuda \
  --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS" \
  --task="\"$TAREA\"" --duration=$SEG --fps=30 --interpolation_multiplier=2 --policy.n_action_steps=1 --policy.temporal_ensemble_coeff=0.005 2>&1 | tee -ia ~/probar_modelo.log
