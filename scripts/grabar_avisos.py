# Lanza lerobot-record con avisos claros en español: voz, notificación y cartel en la terminal.
import os, re, select, subprocess, sys, time
import lerobot.scripts.lerobot_record as rec

ROJO, VERDE, AMAR, FIN = "\033[41;97;1m", "\033[42;30;1m", "\033[43;30;1m", "\033[0m"

def aviso(texto_voz, cartel, color):
    print(f"\n{color}{'':^70}\n{cartel:^70}\n{'':^70}{FIN}\n", flush=True)
    subprocess.Popen(["notify-send", "-u", "normal", "-e", "-t", "4000", cartel])

def log_say(text, play_sounds=True, blocking=False):
    m = re.match(r"Recording episode (\d+)", text)
    if m:
        n = int(m.group(1)) + 1
        aviso(f"Grabando episodio {n}", f"● GRABANDO episodio {n} — mueve el robot", ROJO)
    elif text.startswith("Reset"):
        if guia: guia.nueva()
        aviso("Coloca el bloque", "■ RECOLOCA (bloque o cubos de la guía) — flecha DERECHA para empezar el siguiente", VERDE)
    elif text.startswith("Re-record"):
        aviso("Repetimos", "↺ REPETIR episodio", AMAR)
    elif text.startswith("Stop"):
        aviso("Grabación terminada", "✔ GRABACIÓN TERMINADA — guardando", AMAR)
    else:
        print(text, flush=True)

guia = None
if os.environ.get("GUIA_CUBOS"):   # dataset de colores: sortea y marca dónde va cada cubo (vision/guia_cubos.py)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "vision"))
    sys.path.insert(0, os.path.expanduser("~/robot-aprendizaje-imitacion/scripts/vision"))   # copia en ~
    from guia_cubos import Guia
    guia = Guia(); guia.servir()
    crear = rec.make_robot_from_config
    def make_robot_from_config(cfg):
        robot = crear(cfg)
        obs_original, conectar = robot.get_observation, robot.connect
        def get_observation():
            obs = obs_original(); guia.ver(obs["arriba"]); return obs
        def connect(*a, **k):
            conectar(*a, **k)   # antes del episodio 1 no hay reset: esperar aquí a que estén colocados
            aviso("", "■ COLOCA los cubos como marca la guía (navegador) y pulsa ENTER", VERDE)
            while not select.select([sys.stdin], [], [], 0)[0]:
                get_observation(); time.sleep(1 / 30)
            sys.stdin.readline()
        robot.get_observation, robot.connect = get_observation, connect
        return robot
    rec.make_robot_from_config = make_robot_from_config

rec.log_say = log_say
sys.argv[0] = "lerobot-record"
rec.main()
