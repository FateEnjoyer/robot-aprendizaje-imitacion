#!/bin/bash
# Entrena SmolVLA con el dataset del cubo rojo (lote 16, 20.000 pasos, copia cada 5.000). No sube nada a internet.
source ~/miniforge3/etc/profile.d/conda.sh 2>/dev/null || source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null
conda activate lerobot
set -o pipefail
cd ~
lerobot-train \
  --policy.path=lerobot/smolvla_base \
  --dataset.repo_id=Panchesco4/so101_bloque_rojo \
  --rename_map='{"observation.images.arriba": "observation.images.camera1", "observation.images.pinza": "observation.images.camera2"}' \
  --batch_size=16 --steps=20000 --save_freq=5000 --log_freq=200 --num_workers=8 \
  --policy.device=cuda --policy.push_to_hub=false \
  --output_dir=outputs/train/smolvla_bloque_rojo --job_name=smolvla_bloque_rojo \
  2>&1 | tee ~/entrenamiento_smolvla.log
