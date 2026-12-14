"""¿El modelo va al cubo del color PEDIDO? Se prueba sin robot, con las imágenes de so101_colores.
En cada grabación, desde el arranque del movimiento, se piden los 4 colores y se mira hacia dónde gira la base.
Uso: python prueba_color.py <carpeta pretrained_model> [carpeta del dataset]
Lectura (correlación: 1 = siempre al cubo pedido, 0 = al azar): «color cambiado» es la que cuenta; si solo acierta con
el color grabado, ha memorizado. SmolVLA de colores (14-dic): 0,81 y 0,10.
"""
import os, sys
import cv2, numpy as np, torch
from lerobot.configs.policies import PreTrainedConfig
from lerobot.datasets.lerobot_dataset import LeRobotDataset
from lerobot.policies.factory import get_policy_class, make_pre_post_processors

MODELO = sys.argv[1]
DATOS = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/datasets/so101_colores")
COLORES = ["red", "blue", "green", "yellow"]

def cubos(rgb):
    """Centro (px) de cada cubo. Propio de este dataset: el amarillo sale casi blanco y detectar_cubos.py no lo ve."""
    x0, y0 = 185, 70; z = rgb[y0:265, x0:450].astype(int); R, G, B = z[..., 0], z[..., 1], z[..., 2]; out = {}
    for c, m in dict(red=(R > 110) & (R > 1.6*G), blue=(B > 90) & (B > 1.5*R), green=(G > 90) & (G > 1.3*R) & (G > 1.3*B),
                     yellow=(R > 140) & (G > 130) & (R < 1.5*G)).items():
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9)))
        n, _, st, ce = cv2.connectedComponentsWithStats(m)
        if n > 1 and (i := 1 + np.argmax(st[1:, 4])) and st[i, 4] > 400:
            out[c] = (ce[i][0] + x0, ce[i][1] + y0)
    return out

ds = LeRobotDataset("local/so101_colores", root=DATOS)
h = ds.hf_dataset.with_format("numpy")
ep, A, S = np.array(h["episode_index"]), np.stack(h["action"]), np.stack(h["observation.state"])
casos = []
for e in range(ds.num_episodes):
    i = np.where(ep == e)[0]; a = A[i]; g = a[:, 5]
    abre = np.argmax(g > 20); cierra = abre + np.argmax(g[abre:] < g[abre:abre + 200].max() * 0.6)
    arranca = np.argmax(np.abs(a[:, :5] - a[0, :5]).max(1) > 2)
    it = ds[int(i[arranca])]
    c = cubos((it["observation.images.arriba"].permute(1, 2, 0).numpy() * 255).astype(np.uint8))
    if len(c) == 4:
        casos.append((it, c, next(k for k in COLORES if k in it["task"]), S[i[cierra], 0]))
print(f"{len(casos)} grabaciones con los 4 cubos localizados", flush=True)
# giro de la base que corresponde a cada punto de la imagen, sacado de dónde cerró la pinza la persona
w = np.linalg.lstsq(np.array([[*c[k], 1] for _, c, k, _ in casos]), np.array([p for *_, p in casos]), rcond=None)[0]
giro = lambda xy: np.r_[xy, 1] @ w

p = get_policy_class(PreTrainedConfig.from_pretrained(MODELO).type).from_pretrained(MODELO).cuda().eval()
pre, post = make_pre_post_processors(p.config, pretrained_path=MODELO)
R = []   # (¿color grabado?, giro del cubo pedido, giro del cubo grabado, giro que predice el modelo)
for n, (it, c, suyo, _) in enumerate(casos, 1):
    for k in COLORES:
        torch.manual_seed(0)
        o = {a: b for a, b in it.items() if a.startswith("observation.")}
        o["task"] = f"Pick up the {k} cube and place it in the {k} square"
        with torch.no_grad():
            R.append((k == suyo, giro(c[k]), giro(c[suyo]), post(p.predict_action_chunk(pre(o))).float().cpu().numpy()[0, 49, 0]))
    if n % 10 == 0: print(f"{n}/{len(casos)}", flush=True)
R = np.array(R, float); suyo = R[:, 0] == 1; corr = lambda a, b: np.corrcoef(a, b)[0, 1]
print(f"color grabado: {corr(R[suyo, 3], R[suyo, 1]):.2f}")
print(f"color cambiado: {corr(R[~suyo, 3], R[~suyo, 1]):.2f} hacia el cubo pedido, {corr(R[~suyo, 3], R[~suyo, 2]):.2f} hacia el de la grabación")
