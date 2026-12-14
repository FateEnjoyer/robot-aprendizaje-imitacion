#!/bin/bash
# Averigua cuáles son tus brazos y tus cámaras y lo apunta en robots_comun.sh y calibrar.sh. Uso: bash ~/identificar.sh
# Con todo conectado: pide desenchufar cada aparato y mira cuál desaparece.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
DEV=${DEV:-/dev}   # DEV=<carpeta> solo para ensayar sin aparatos
lista() { ls $DEV/serial/by-id/* $DEV/v4l/by-path/*-video-index0 2>/dev/null | grep -v 'usbv[0-9]' | sort; }
identificar() {   # $1 = nombre para la persona, $2 = carpeta donde tiene que estar
  local antes
  while true; do
    antes=$(lista)
    read -rp "Desenchufa el USB de $1 y pulsa Enter... " || exit 1; sleep 1
    RUTA=$(comm -23 <(echo "$antes") <(lista))
    read -rp "Vuelve a enchufarlo en el mismo sitio y pulsa Enter... " || exit 1; sleep 2
    [[ "$RUTA" == "$DEV/$2/"* && "$RUTA" != *$'\n'* && -e "$RUTA" ]] && { echo "  ✓ $1"; echo; return; }
    echo "  ✗ No lo he reconocido. Desenchufa solo ese y repite."; echo
  done
}
echo "Deja conectados los dos brazos y las dos cámaras. No toques nada hasta que te lo pida."; echo
identificar "el brazo SEGUIDOR (el que hace la tarea)" serial/by-id; F=$RUTA
identificar "el brazo MAESTRO (el que mueves tú)" serial/by-id; L=$RUTA
identificar "la cámara DE LA PINZA" v4l/by-path; PINZA=$RUTA
identificar "la cámara DE ARRIBA" v4l/by-path; ARRIBA=$RUTA
[ "$F" != "$L" ] && [ "$PINZA" != "$ARRIBA" ] || { echo "✗ Has desenchufado dos veces el mismo. Vuelve a empezar; no he cambiado nada."; exit 1; }
sed -i "s#^F=.*#F=$F#; s#^L=.*#L=$L#" robots_comun.sh calibrar.sh
sed -i "s#^PINZA=.*#PINZA=\$(readlink -f $PINZA)#; s#^ARRIBA=.*#ARRIBA=\$(readlink -f $ARRIBA)#" robots_comun.sh
echo "✓ Guardado. Deja siempre cada cámara en el mismo USB; si la cambias, repite esto."
