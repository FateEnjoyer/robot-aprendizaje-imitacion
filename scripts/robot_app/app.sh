#!/bin/bash
# Arranca la app de robots y la abre en Brave como ventana propia.
pkill -f "^/home/francisco/miniforge3/envs/lerobot/bin/python /home/francisco/robot_app/server.py" 2>/dev/null; sleep 0.5
nohup ~/miniforge3/envs/lerobot/bin/python ~/robot_app/server.py > ~/robot_app/logs/server.log 2>&1 &
for i in $(seq 1 30); do curl -s -o /dev/null http://127.0.0.1:8765/api/state && break; sleep 0.3; done
brave-browser --app=http://127.0.0.1:8765 >/dev/null 2>&1 &
