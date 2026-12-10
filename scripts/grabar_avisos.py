# Lanza lerobot-record con avisos claros en español: voz, notificación y cartel en la terminal.
import re, subprocess, sys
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
        aviso("Coloca el bloque", "■ RECOLOCA el bloque — flecha DERECHA para empezar el siguiente", VERDE)
    elif text.startswith("Re-record"):
        aviso("Repetimos", "↺ REPETIR episodio", AMAR)
    elif text.startswith("Stop"):
        aviso("Grabación terminada", "✔ GRABACIÓN TERMINADA — guardando", AMAR)
    else:
        print(text, flush=True)

rec.log_say = log_say
sys.argv[0] = "lerobot-record"
rec.main()
