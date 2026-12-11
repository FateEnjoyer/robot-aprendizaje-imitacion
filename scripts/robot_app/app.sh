#!/bin/bash
# Arranca la app de robots y la abre en Brave como ventana propia.
# si ya está en marcha, solo abre la ventana (matarlo dejaría huérfana una grabación en curso)
if curl -s -o /dev/null -m 1 http://127.0.0.1:8765/api/state; then brave-browser --app=http://127.0.0.1:8765 >/dev/null 2>&1 & exit 0; fi
nohup ~/miniforge3/envs/lerobot/bin/python ~/robot_app/server.py > ~/robot_app/logs/server.log 2>&1 &
for i in $(seq 1 30); do curl -s -o /dev/null http://127.0.0.1:8765/api/state && break; sleep 0.3; done
brave-browser --app=http://127.0.0.1:8765 >/dev/null 2>&1 &
