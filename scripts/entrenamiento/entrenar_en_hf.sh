#!/bin/bash
# ===================== CONFIGURACIÓN (cambia aquí los valores) =====================
# El modelo que funciona (act_bloque_rojo, carpeta final) se entrenó con PASOS=20000 LOTE=8 PROCESOS=16 APARTAR=0
# GUARDAR_CADA=20000 VALIDAR_CADA=0 (con APARTAR=0 hace falta) y sin --policy.use_amp (sale de su train_config.json).
# Los valores de abajo son de otro intento. El entrenamiento.log de la raíz del repo de HF también es de otro intento.
GRAFICA=h200        # h200 | a100-large | l40sx1 | l4x1 | a10g-large ...
TOPE=75m            # tiempo máximo: al llegar se corta (y deja de cobrar)
PASOS=50000         # steps de entrenamiento
LOTE=16             # batch_size
LR=1e-5             # learning rate (modelo y visión)
CHUNK=100           # chunk_size de ACT (movimientos que planea de golpe)
GUARDAR_CADA=10000  # save_freq: cada cuántos pasos guarda una copia del modelo
VALIDAR_CADA=5000   # eval_steps: cada cuántos pasos mide con los episodios apartados
APARTAR=0.1         # eval_split: fracción de episodios apartados para validar (0 = ninguno)
AUMENTO=true        # variaciones de luz/color en las imágenes (true/false)
PROCESOS=32         # num_workers: procesos que cargan los datos
DATASET=Panchesco4/so101_bloque_rojo
REPO_MODELO=Panchesco4/act_bloque_rojo_intento   # otro repo: no pisar el modelo que funciona (act_bloque_rojo)
# ===================================================================================
# Uso: bash ~/entrenar_en_hf.sh        Ver: hf jobs ps | hf jobs logs -f <ID> | hf jobs cancel <ID>
source ~/miniforge3/etc/profile.d/conda.sh && conda activate lerobot
export HF_TOKEN=$(cat ~/.cache/huggingface/token)
echo "Gráfica $GRAFICA | tope $TOPE | pasos $PASOS | lote $LOTE | lr $LR | chunk $CHUNK | guardar $GUARDAR_CADA | procesos $PROCESOS"
read -p "¿Lanzar? (s/n) " r; [ "$r" = "s" ] || exit 0
SCRIPT="set -eo pipefail
apt-get update -qq && apt-get install -y -qq ffmpeg > /dev/null
pip install -q 'lerobot[dataset,training]==0.7.0'
nvidia-smi --query-gpu=name,memory.total --format=csv
OUT=/work/outputs/train/act; mkdir -p /work && cd /work
subir() { [ -d \$OUT/checkpoints ] && hf upload $REPO_MODELO \$OUT/checkpoints checkpoints --quiet || true; hf upload $REPO_MODELO /work/entrenamiento.log entrenamiento.log --quiet || true; }
trap subir EXIT   # sube lo que haya aunque el entrenamiento falle
( while true; do sleep 600; subir; done ) &
lerobot-train --dataset.repo_id=$DATASET \
 --dataset.image_transforms.enable=$AUMENTO --dataset.image_transforms.backend=gpu --dataset.image_transforms.gpu_compile=false \
 --dataset.eval_split=$APARTAR --eval_steps=$VALIDAR_CADA \
 --policy.type=act --policy.device=cuda --policy.push_to_hub=false --policy.use_amp=true \
 --policy.chunk_size=$CHUNK --policy.n_action_steps=$CHUNK \
 --policy.optimizer_lr=$LR --policy.optimizer_lr_backbone=$LR \
 --batch_size=$LOTE --steps=$PASOS --save_freq=$GUARDAR_CADA --log_freq=100 \
 --num_workers=$PROCESOS --persistent_workers=true --prefetch_factor=4 \
 --output_dir=\$OUT --job_name=act 2>&1 | tee /work/entrenamiento.log
echo ENTRENAMIENTO_OK"
hf jobs run --detach --flavor "$GRAFICA" --timeout "$TOPE" --secrets HF_TOKEN python:3.12 -- bash -c "$SCRIPT"
