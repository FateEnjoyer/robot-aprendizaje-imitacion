#!/bin/bash
# Entrena SmolVLA con el dataset de colores (100 episodios: rojo, azul, verde, amarillo) en el portátil de la 4090.
# Uso:  bash entrenar_smolvla_colores.sh [IP_del_Acer]
# El dataset se baja por la wifi desde el Acer (allí: cd ~/datasets && python3 -m http.server). No usa Hugging Face.
set -eo pipefail   # sin pipefail, un fallo de lerobot-train antes de «| tee» no para el script
IP=${1:-192.168.1.60}
DS=~/datasets/so101_colores

# 1. Traer el dataset si no está ya
if [ ! -f "$DS/meta/info.json" ]; then
  mkdir -p ~/datasets && cd ~/datasets
  wget -q --show-progress -r -np -nH -R 'index.html*' "http://$IP:8000/so101_colores/"
fi
# Comprobación: deben ser 100 episodios
python3 -c "import json,sys; n=json.load(open('$DS/meta/info.json'))['total_episodes']; print('episodios:',n); sys.exit(n!=100)"

# 2. Entrenar. Lote 32 (la guía oficial usa 64); el ritmo de aprendizaje baja hasta el último paso.
# Aumento de imágenes SIN saturación ni tono: los cubos se distinguen por el color (el JSON sustituye la lista por defecto).
source ~/miniforge3/etc/profile.d/conda.sh 2>/dev/null || source ~/anaconda3/etc/profile.d/conda.sh 2>/dev/null
conda activate lerobot
cd ~
PASOS=30000
lerobot-train \
  --policy.path=lerobot/smolvla_base \
  --dataset.repo_id=local/so101_colores --dataset.root=$DS \
  --rename_map='{"observation.images.arriba": "observation.images.camera1", "observation.images.pinza": "observation.images.camera2"}' \
  --dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=3 \
  --dataset.image_transforms.tfs='{"brightness":{"weight":1.0,"type":"ColorJitter","kwargs":{"brightness":[0.8,1.2]}},"contrast":{"weight":1.0,"type":"ColorJitter","kwargs":{"contrast":[0.8,1.2]}},"sharpness":{"weight":1.0,"type":"SharpnessJitter","kwargs":{"sharpness":[0.5,1.5]}},"affine":{"weight":1.0,"type":"RandomAffine","kwargs":{"degrees":[-5,5],"translate":[0.05,0.05]}}}' \
  --batch_size=32 --steps=$PASOS --policy.scheduler_decay_steps=$PASOS --save_freq=5000 --log_freq=200 --num_workers=8 \
  --policy.device=cuda --policy.push_to_hub=false \
  --output_dir=outputs/train/smolvla_colores --job_name=smolvla_colores \
  2>&1 | tee ~/entrenamiento_smolvla_colores.log
