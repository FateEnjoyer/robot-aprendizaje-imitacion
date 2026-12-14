#!/bin/bash
# Graba episodios del bloque rojo. Uso: bash ~/grabar_bloque.sh [num_episodios]   (por defecto 40)
# Si ya hay episodios grabados, CONTINUA donde lo dejaste.
# Teclas: tras cada episodio el reset espera (hasta 10 min): recoloca el bloque y pulsa flecha DERECHA para empezar el siguiente. Durante el episodio: DERECHA = terminar antes; IZQUIERDA = repetir; ESC = parar y guardar.
source ~/robots_comun.sh
N=${1:-40}
ROOT=~/datasets/so101_bloque_rojo
RESUME=false; [ -d "$ROOT/meta" ] && RESUME=true && echo "Continuando dataset existente en $ROOT"
python ~/grabar_avisos.py --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS" \
  --teleop.type=so101_leader --teleop.port=$L --teleop.id=bravo_leader \
  --dataset.repo_id=local/so101_bloque_rojo --dataset.root=$ROOT --dataset.single_task="\"$TAREA\"" \
  --dataset.num_episodes=$N --dataset.episode_time_s=${EP_S:-20} --dataset.reset_time_s=${RESET_S:-600} --dataset.fps=30 \
  --dataset.push_to_hub=false --display_data=true --play_sounds=false --resume=$RESUME 2>&1 | tee -ia ~/grabar_bloque.log
