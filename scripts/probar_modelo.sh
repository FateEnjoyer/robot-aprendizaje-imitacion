#!/bin/bash
# Prueba un modelo entrenado en el robot (autónomo, sin grabar). Ctrl+C para parar.
# Uso: bash ~/probar_modelo.sh [paso] [segundos]     ej: bash ~/probar_modelo.sh final 30
PASO=${1:-final}; SEG=${2:-30}
source ~/robots_comun.sh
M=~/modelos/act_bloque_rojo/$PASO
if [ ! -f "$M/pretrained_model/model.safetensors" ]; then
  echo "Descargando modelo del paso $PASO..."
  hf download Panchesco4/act_bloque_rojo --include "checkpoints/$PASO/pretrained_model/*" --local-dir ~/modelos/act_bloque_rojo/tmp || exit 1
  mkdir -p "$M" && mv ~/modelos/act_bloque_rojo/tmp/checkpoints/$PASO/pretrained_model "$M/" && rm -rf ~/modelos/act_bloque_rojo/tmp
fi
echo "Coloca el bloque en el recuadro central. El robot se movera SOLO durante $SEG s."
read -p "Pulsa Enter para empezar (Ctrl+C para parar en cualquier momento)..."
lerobot-rollout --strategy.type=base --policy.path="$M/pretrained_model" --policy.device=cuda \
  --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS" \
  --task="\"$TAREA\"" --duration=$SEG --fps=30 --interpolation_multiplier=2 --policy.n_action_steps=1 --policy.temporal_ensemble_coeff=0.005 2>&1 | tee -a ~/probar_modelo.log
