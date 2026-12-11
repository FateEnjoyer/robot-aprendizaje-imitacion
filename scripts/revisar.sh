#!/bin/bash
# Revisión diaria del repo (control de errores). No toca el robot ni las cámaras. Uso: bash scripts/revisar.sh
# Comprueba: sintaxis de scripts, JSON, enlaces y rutas de los documentos, copias en ~, simulación y prueba con robot falso
# de ir_a_punto.py, y que todo está subido. Lo que esto no ve (lógica, documentos que se contradicen): revisión a mano.
cd "$(dirname "$0")/.." || exit 1
PY=~/miniforge3/envs/lerobot/bin/python
FALLOS=0; mal() { echo "  ✗ $*"; FALLOS=$((FALLOS + 1)); }

echo "1. Sintaxis"
for f in $(git ls-files '*.sh'); do bash -n "$f" 2>/dev/null || mal "bash: $f"; done
for f in $(git ls-files '*.py'); do $PY -m py_compile "$f" 2>/dev/null || mal "python: $f"; done
for f in $(git ls-files '*.json'); do $PY -m json.tool "$f" >/dev/null 2>&1 || mal "json: $f"; done

echo "2. Rutas y enlaces de los documentos"
MDS=$(git ls-files '*.md')
for p in $(grep -ohE '(scripts|docs|calibracion)/[A-Za-z0-9_./-]+\.(py|sh|md|json|txt|jpg|gif|mp4)' $MDS | sort -u); do
  [ -e "$p" ] || mal "no existe $p"; done
for f in $MDS; do
  for l in $(grep -oE '\]\([^)# ]+' "$f" | sed 's/^](//' | grep -v '^http'); do   # sin #ancla ni "título"
    [ -e "$(dirname "$f")/$l" ] || mal "enlace roto en $f: $l"; done
done

echo "3. Copias en ~ iguales a las del repo (los scripts se ejecutan desde ~)"
# lista sacada de los propios scripts (los ~/X.sh|py que se usan) más los que se lanzan a mano desde ~
for f in $(grep -ohE '~/[A-Za-z_]+\.(sh|py)' $(git ls-files scripts) | sed 's#~/##' | sort -u) practicar.sh calibrar.sh prueba_smolvla.sh; do
  r=$(git ls-files "scripts/$f" "scripts/*/$f" | head -1); [ -n "$r" ] || continue   # no es del repo (p. ej. un log)
  [ -e ~/"$f" ] || { mal "falta la copia ~/$f"; continue; }
  cmp -s "$r" ~/"$f" || mal "~/$f distinto de $r"; done
for f in server.py worker.py index.html app.sh; do [ -e ~/robot_app/$f ] && { cmp -s scripts/robot_app/$f ~/robot_app/$f || mal "~/robot_app/$f distinto"; }; done

echo "4. Cinemática: simulación de todas las zonas y prueba con robot falso"
for z in amarillo rojo verde azul cruz; do   # llegar encima de cada zona; bajar a coger lo cubre la prueba con robot falso
  (cd scripts/cinematica && $PY ir_a_punto.py $z --simular >/dev/null 2>&1) || mal "ir_a_punto $z --simular"; done
(cd scripts/cinematica && $PY prueba_ir_a_punto.py 2>&1 | grep -q "TODO OK") || mal "prueba_ir_a_punto.py (ejecútala para ver el fallo)"

echo "5. Git"
[ -z "$(git status --porcelain)" ] || mal "hay cambios sin subir: $(git status --porcelain | wc -l) archivos"
git fetch -q 2>/dev/null || mal "sin conexión con GitHub: no puedo comprobar que está subido"
[ "$(git rev-parse @)" = "$(git rev-parse @{u} 2>/dev/null)" ] || mal "la rama no coincide con GitHub (falta push o pull)"

echo; [ $FALLOS -eq 0 ] && echo "REVISIÓN OK ($(date +%F))" || { echo "$FALLOS FALLOS"; exit 1; }
