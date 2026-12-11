#!/bin/bash
# Entrena ACT con el dataset del bloque rojo (40 ep x 20 s, 30 fps, 2 camaras). LeRobot 0.7.0 + GPU CUDA (RTX 4090).
# Uso: conda activate lerobot && bash entrenar_hf.sh   (igual que entrenar.sh, pero baja el dataset de Hugging Face)
set -eo pipefail   # sin pipefail, un fallo de lerobot-train antes de «| tee» no para el script
cd "$(dirname "$0")"
# El dataset se descarga de Hugging Face (público: no hace falta iniciar sesión)
lerobot-train \
  --dataset.repo_id=Panchesco4/so101_bloque_rojo \
  --dataset.image_transforms.enable=true `# variaciones de luz/color/nitidez: aguanta cambios de iluminacion` \
  --dataset.eval_split=0.1 --eval_steps=2000 `# 4 episodios apartados para medir si memoriza (eval_loss)` \
  --policy.type=act --policy.device=cuda --policy.push_to_hub=false \
  --policy.use_amp=true `# precision mixta: ~2x mas rapido en la 4090` \
  --policy.chunk_size=100 `# planea ~3,3 s de movimiento de golpe` \
  --policy.optimizer_lr=1e-5 --policy.optimizer_lr_backbone=1e-5 \
  --batch_size=32 --steps=40000 `# ~55 pasadas por el dataset` \
  --save_freq=5000 `# guarda cada 5000 pasos para probar varios` \
  --num_workers=8 \
  --output_dir=outputs/train/act_bloque_rojo --job_name=act_bloque_rojo 2>&1 | tee entrenamiento.log
echo
echo "eval_loss por paso (el mejor modelo suele estar donde es mas bajo):"
grep -o "step [0-9]*: eval_loss=[0-9.]*" entrenamiento.log
echo "LISTO. Traer al portatil la carpeta entera: outputs/train/act_bloque_rojo/checkpoints"
