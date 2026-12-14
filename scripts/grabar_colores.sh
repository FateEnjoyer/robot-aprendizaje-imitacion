#!/bin/bash
# Graba el dataset de colores (B3) con la guía de cubos: 4 cubos en sitios sorteados, se coge el del color pedido.
# Uso: bash ~/grabar_colores.sh <red|blue|green|yellow> [num_episodios]   (por defecto 25). Todas las tandas van al mismo dataset.
# Guía en el navegador: http://127.0.0.1:8767  · Teclas como en grabar_bloque.sh (DERECHA, IZQUIERDA, ESC).
source ~/robots_comun.sh
C=$1; N=${2:-25}
case "$C" in red|blue|green|yellow) ;; *) echo "Color: red, blue, green o yellow"; exit 1;; esac
ROOT=~/datasets/so101_colores
RESUME=false; [ -d "$ROOT/meta" ] && RESUME=true && echo "Continuando dataset existente en $ROOT"
# ventana pequeña y flotante (regla de Forge por el título «Guia cubos»), abierta cuando la guía ya responde
(until curl -s -o /dev/null -m 1 http://127.0.0.1:8767/; do sleep 1; done; brave-browser --app=http://127.0.0.1:8767/ --window-size=680,540 >/dev/null 2>&1) &
GUIA_CUBOS=1 python ~/grabar_avisos.py --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS" \
  --teleop.type=so101_leader --teleop.port=$L --teleop.id=bravo_leader \
  --dataset.repo_id=local/so101_colores --dataset.root=$ROOT --dataset.single_task="\"Pick up the $C cube and place it in the $C square\"" \
  --dataset.num_episodes=$N --dataset.episode_time_s=${EP_S:-20} --dataset.reset_time_s=${RESET_S:-600} --dataset.fps=30 \
  --dataset.push_to_hub=false --display_data=true --play_sounds=false --resume=$RESUME 2>&1 | tee -ia ~/grabar_colores.log
