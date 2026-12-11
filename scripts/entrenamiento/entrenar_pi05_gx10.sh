#!/bin/bash
# Entrena pi0.5 con el dataset de colores en el ASUS GX10 (ARM + GB10, 128 GB). Sin cuenta de Hugging Face en ese equipo.
# Uso (en el GX10):  wget -qO- 192.168.1.60:8000/g|bash
# Desde el Acer (allí: cd ~/compartir_gx10 && python3 -m http.server) baja el dataset y el tokenizer de PaliGemma
# (con licencia de Google: se descarga en el Acer con la cuenta propia y aquí solo se copian sus archivos, sin token).
set -eo pipefail   # sin pipefail, un fallo de lerobot-train antes de «| tee» no para el script
IP=${1:-192.168.1.60}
ENV=~/lerobot-pi05      # entorno aparte: no toca nada de lo que ya tenga el equipo
D=~/pi05_colores
mkdir -p $D && cd $D

# 1. Entorno: PyTorch para ARM con CUDA 13 (el GB10 lo necesita) y después LeRobot 0.7.0 con el extra de pi
if [ ! -x $ENV/bin/lerobot-train ]; then
  python3 -m venv $ENV
  $ENV/bin/pip install -q -U pip
  $ENV/bin/pip install -q torch torchvision torchcodec --index-url https://download.pytorch.org/whl/cu130
fi
# En 0.7, leer datasets y entrenar son extras aparte (dataset va dentro de training)
$ENV/bin/python -c "import datasets, accelerate" 2>/dev/null || $ENV/bin/pip install -q 'lerobot[pi,training]==0.7.0'
# Comprobación: la gráfica se ve y torchcodec carga (sin él, leer los vídeos va 5-6 veces más lento)
$ENV/bin/python -c "import torch, torchcodec; assert torch.cuda.is_available(), 'sin CUDA'; print('torch', torch.__version__, torch.cuda.get_device_name(0), '| torchcodec', torchcodec.__version__)"

# 2. Dataset y tokenizer desde el Acer
for x in so101_colores paligemma_tokenizer; do
  [ -e $x ] || wget -q --show-progress -r -np -nH -R 'index.html*' "http://$IP:8000/$x/"
done
python3 -c "import json,sys; n=json.load(open('so101_colores/meta/info.json'))['total_episodes']; print('episodios:', n); sys.exit(n!=100)"

# Copia local del modelo base: los pesos solo se enlazan; en el preprocesador, el tokenizer de Google (con licencia,
# pide cuenta) se cambia por la carpeta local. --policy.text_tokenizer_name no basta: el preprocesador guardado manda.
B=$D/pi05_base
if [ ! -f $B/policy_preprocessor.json ]; then
  S=$($ENV/bin/python -c "from huggingface_hub import snapshot_download; print(snapshot_download('lerobot/pi05_base'))")
  mkdir -p $B && ln -sf $S/model.safetensors $B/ && cp $S/*.json $B/
  sed -i "s#google/paligemma-3b-pt-224#$D/paligemma_tokenizer#g" $B/*.json
fi
grep -q "$D/paligemma_tokenizer" $B/policy_preprocessor.json

# 3. Entrenar. Fine-tune completo en bf16 (como openpi y la guía de LeRobot), lote 32, 8.000 pasos, copia cada 2.000 (~46 h a 20,5 s/paso).
# Cámaras: arriba -> base_0_rgb, pinza -> left_wrist_0_rgb; la tercera que espera pi0.5 va vacía (empty_cameras=1).
# Aumento de imagen SIN saturación ni tono, igual que en SmolVLA: los cubos se distinguen por el color.
# Se hace en la gráfica: en el procesador ARM, el filtro de nitidez falla (Xbyak "label is too far").
PASOS=8000   # casos publicados: el mejor punto ronda 1.600-2.500 muestras por episodio; con más, memoriza
$ENV/bin/lerobot-train \
  --policy.type=pi05 --policy.pretrained_path=$B \
  --policy.text_tokenizer_name=$D/paligemma_tokenizer \
  --dataset.repo_id=local/so101_colores --dataset.root=$D/so101_colores \
  --rename_map='{"observation.images.arriba": "observation.images.base_0_rgb", "observation.images.pinza": "observation.images.left_wrist_0_rgb"}' \
  --policy.empty_cameras=1 --policy.dtype=bfloat16 --policy.gradient_checkpointing=true \
  --dataset.image_transforms.enable=true --dataset.image_transforms.max_num_transforms=3 \
  --dataset.image_transforms.backend=gpu --dataset.image_transforms.gpu_compile=false \
  --dataset.image_transforms.tfs='{"brightness":{"weight":1.0,"type":"ColorJitter","kwargs":{"brightness":[0.8,1.2]}},"contrast":{"weight":1.0,"type":"ColorJitter","kwargs":{"contrast":[0.8,1.2]}},"sharpness":{"weight":1.0,"type":"SharpnessJitter","kwargs":{"sharpness":[0.5,1.5]}},"affine":{"weight":1.0,"type":"RandomAffine","kwargs":{"degrees":[-5,5],"translate":[0.05,0.05]}}}' \
  --batch_size=32 --steps=$PASOS --save_freq=2000 --log_freq=100 --num_workers=12 \
  --policy.device=cuda --policy.push_to_hub=false \
  --output_dir=$D/outputs/pi05_colores_8k --job_name=pi05_colores_8k \
  2>&1 | tee $D/entrenamiento_pi05.log
