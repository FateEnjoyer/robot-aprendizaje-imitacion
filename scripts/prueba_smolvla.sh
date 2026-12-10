#!/bin/bash
# Prueba de 100 pasos de SmolVLA con el dataset del cubo rojo: comprueba que funciona, la memoria y el tiempo por paso.
# El modelo que sale NO sirve (muy pocos pasos). Se puede borrar: rm -rf ~/outputs/train/smolvla_prueba
source ~/miniforge3/etc/profile.d/conda.sh && conda activate lerobot
cd ~
rm -rf ~/outputs/train/smolvla_prueba   # si quedó de un intento anterior, LeRobot se negaría a escribir encima

lerobot-train \
  --policy.path=lerobot/smolvla_base \
  --dataset.repo_id=local/so101_bloque_rojo \
  --dataset.root=$HOME/datasets/so101_bloque_rojo \
  --rename_map='{"observation.images.arriba": "observation.images.camera1", "observation.images.pinza": "observation.images.camera2"}' \
  --batch_size=8 --steps=100 --log_freq=20 --num_workers=4 \
  --policy.device=cuda --policy.push_to_hub=false \
  --output_dir=outputs/train/smolvla_prueba --job_name=smolvla_prueba \
  2>&1 | tee ~/prueba_smolvla.log
