#!/bin/bash
# Sirve pi0.5 por la red para mover el robot desde el Acer. Uso (GX10):  wget -qO- 192.168.1.60:8000/s|bash   Parar: Ctrl+C
D=~/pi05_colores; E=~/lerobot-pi05/bin; IP=${1:-192.168.1.21}
$E/python -c "import zenoh, msgpack" 2>/dev/null || $E/pip install -q 'lerobot[remote]==0.7.0' || exit 1
wget -qO $D/servidor_pi05.yaml http://192.168.1.60:8000/servidor_pi05.yaml || exit 1
# El servidor exige recibir todas las cámaras de la configuración, y pi0.5 lleva una tercera vacía (enmascarada: no influye).
# Se sirve una copia sin ella: archivos enlazados y solo config.json cambiado. El modelo original no se toca.
M=$D/outputs/pi05_colores_8k/checkpoints/008000/pretrained_model; C=$D/pi05_servir; mkdir -p $C
for f in $M/*; do ln -sfn $f $C/; done; rm -f $C/config.json
$E/python - $M/config.json $C/config.json <<'PY' || exit 1
import json, sys
c = json.load(open(sys.argv[1])); f = c["input_features"]; print("Entradas del modelo:", {k: v["shape"] for k, v in f.items()})
img = ["observation.images.base_0_rgb", "observation.images.left_wrist_0_rgb"]
assert all(k in f for k in img + ["observation.state"]), "faltan las cámaras con las que se entrenó"
# En el orden de f: pi0.5 distingue las cámaras por su posición, y entrenó con la pinza primero (al revés acierta 0,67 en vez de 0,86)
c["input_features"] = {k: {"type": "VISUAL", "shape": [3, 480, 640]} if k in img else v for k, v in f.items() if k in img + ["observation.state"]}
c["empty_cameras"] = 0; c["gradient_checkpointing"] = False   # esto último solo sirve al entrenar
json.dump(c, open(sys.argv[2], "w"), indent=2)
PY
$E/lerobot-policy-server --config_path=$D/servidor_pi05.yaml --zenoh.listen_endpoints="[tcp/$IP:7447]" \
  --model.repo_or_path=$C 2>&1 | tee -i $D/servidor_pi05.log
