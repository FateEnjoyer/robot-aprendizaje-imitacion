#!/bin/bash
# Teleoperacion con las camaras en pantalla, SIN grabar. Ctrl+C para salir.
source ~/robots_comun.sh
lerobot-teleoperate --robot.type=so101_follower --robot.port=$F --robot.id=bravo_follower --robot.cameras="$CAMS" \
  --teleop.type=so101_leader --teleop.port=$L --teleop.id=bravo_leader --display_data=true
