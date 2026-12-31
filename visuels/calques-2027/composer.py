"""Composition « 2027 » : masques d'écrêtage, clarté, flous gaussien et directionnel, paillettes. usage : python3 composer.py"""
import os, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); W, H = 2160, 2700
rng = np.random.default_rng(27); g = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)
C = lambda r, v, b: np.float32([b, v, r]) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = xx / W, yy / H
ramp = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))[..., None]
screen = lambda a, b: 1 - (1 - a) * (1 - np.clip(b, 0, 1))
def motion(im, n, deg):
    n |= 1; k = np.zeros((n, n), np.float32); c = n // 2; a = np.deg2rad(deg); p = (round(np.cos(a) * c), round(-np.sin(a) * c))
    cv2.line(k, (c - p[0], c - p[1]), (c + p[0], c + p[1]), 1, 2, cv2.LINE_AA); return cv2.filter2D(im, -1, k / k.sum(), borderType=cv2.BORDER_REPLICATE)
def clarte(im, a):                       # contraste local pondéré sur les tons moyens (curseur « Clarté »)
    L = im.mean(2); d = L - g(L, 38); w = 1 - np.abs(2 * np.clip(L, 0, 1) - 1) ** 2
    return np.clip(im + (a * d * w)[..., None], 0, 1)

# --- photo redressée ---
s = cv2.imread(D + '/../calques-semaine/source-palmeraie.jpg').astype(np.float32) / 255
R = cv2.getRotationMatrix2D((480, 640), 18, 1); R[:, 2] += [174.3, 117]
x0, y0, w = 330, 311, 803; z = W / w; T = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z], [0, 0, 1]]) @ np.vstack([R, [0, 0, 1]])
im = cv2.warpAffine(s, np.float32(T[:2]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
per = np.int32([(432,622),(462,622),(466,665),(468,700),(440,745),(425,775),(385,825),(372,880),(335,882),(340,838),(326,832),(345,785),(372,745),(385,690),(400,650),(430,650)])
f = np.zeros(s.shape[:2], np.uint8); cv2.fillPoly(f, [per], 1); k3 = np.ones((3, 3), np.uint8)
gm = np.full_like(f, 0); gm[cv2.dilate(f, k3, iterations=4) > 0] = 2; gm[f > 0] = 3; gm[cv2.erode(f, k3, iterations=4) > 0] = 1
cv2.grabCut((s * 255).astype(np.uint8), gm, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
P = np.clip(cv2.warpAffine(g(((gm == 1) | (gm == 3)).astype(np.float32), .7), np.float32(T[:2]), (W, H), flags=cv2.INTER_CUBIC), 0, 1)[..., None]
sharp = clarte(np.clip(im + .22 * (im - g(im, 5)), 0, 1), .38)

# --- version lumineuse (dans les chiffres) et version nuit (fond) ---
L = sharp.mean(2, keepdims=True); hi = ramp(L[..., 0], .45, .95) * .7
jour = np.clip(((sharp * .72 + L * .28) * (1 - hi) + L * C(275, 226, 140) * hi) * np.float32([.92, 1.03, 1.12]) * 1.14, 0, 1)
jour = screen(jour, C(255, 205, 100) * np.exp(-(((X - .60) / .42) ** 2 + ((Y - .34) / .13) ** 2))[..., None] * .62)
h = 1 - np.clip(g(P[..., 0], 8) * 1.6, 0, 1); flou = g(im * h[..., None], 26) / np.maximum(g(h, 26), 1e-3)[..., None]
N = flou.mean(2, keepdims=True); nuit = (N * .75 + flou * .25) * C(26, 92, 62) * 1.0 + C(3, 17, 12)
o = nuit * (1 - .55 * ramp(np.hypot((X - .55) / .8, (Y - .5) / .7), .45, 1.1))
# sol : l'herbe déborde des chiffres
sol = np.exp(-(((X - .40) / .30) ** 2 + ((Y - .655) / .050) ** 2))[..., None]; sol = np.clip(sol * 1.25, 0, 1) * ramp(Y, .585, .64)
o = o * (1 - sol) + jour * .92 * sol

# --- chiffres ---
F = ImageFont.truetype(D + '/../polices/anton.ttf', 1000); DW, DH, GAP, DX, DY = 456, 920, 24, 132, 820
def digit(c, col, y):
    a = Image.new('L', (1400, 1600)); ImageDraw.Draw(a).text((300, 100), c, 255, F); a = a.crop(a.getbbox()).resize((DW, DH), Image.LANCZOS)
    m = Image.new('L', (W, H)); m.paste(a, (DX + col * (DW + GAP), y)); return np.asarray(m, np.float32) / 255
M202 = np.clip(digit('2', 0, DY) + digit('0', 1, DY) + digit('2', 2, DY), 0, 1); M7 = digit('7', 3, DY)
def relief(m, dep, soft):
    d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5); hgt = g(np.minimum(d, dep), soft)
    return cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) / 8, d
# ombre portée puis masque d'écrêtage de la photo
omb = g(np.roll(M202, (26, 16), (0, 1)), 26)[..., None]; o = o * (1 - .60 * omb * (1 - sol * .8))
m = M202[..., None]; inn = 1 - g(np.roll(1 - M202, (18, 14), (0, 1)), 16)[..., None]
o = o * (1 - m) + jour * (.50 + .50 * inn) * m
gx, gy, d = relief(M202, 7, 1.2); lis = np.clip(1 - np.abs(d - 3.5) / 3.5, 0, 1)[..., None] * m
o = o * (1 - lis * .9) + (C(255, 214, 120) * (.65 + 1.4 * np.clip(-(gx + gy), -.35, .6))[..., None]) * lis * .9

# --- paillettes (sequins orientés au hasard) ---
def paillettes(p, seed):
    r = np.random.default_rng(seed); pts = np.ones((H, W), np.uint8); ys, xs = np.mgrid[0:H:p, 0:W:p]
    xs = xs + (np.arange(xs.shape[0]) % 2)[:, None] * p / 2; xs = np.clip(xs + r.normal(0, p * .13, xs.shape), 0, W - 1).astype(int); ys = np.clip(ys + r.normal(0, p * .13, ys.shape), 0, H - 1).astype(int)
    pts[ys, xs] = 0; dist, lab = cv2.distanceTransformWithLabels(pts, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    n = lab.max() + 1; cx, cy = np.zeros(n, np.float32), np.zeros(n, np.float32); cx[lab[ys, xs]] = xs; cy[lab[ys, xs]] = ys
    nx, ny = r.normal(0, .42, n).astype(np.float32), r.normal(0, .42, n).astype(np.float32)
    v = .42 - .55 * (nx[lab] + ny[lab]) - .35 * ((xx - cx[lab]) * nx[lab] + (yy - cy[lab]) * ny[lab]) / p * 2
    v += (r.random(n) > .93)[lab] * .6; return np.clip(v, .04, 1.25) * (1 - .55 * np.clip((dist / p - .38) / .22, 0, 1))
or_ = lambda v: np.stack([np.interp(v, [0, .3, .6, .9, 1.25], [c[i] for c in ((.02, .20, .40), (.06, .50, .80), (.24, .76, .98), (.62, .92, 1.0), (.96, 1.0, 1.0))]) for i in range(3)], -1).astype(np.float32)
v = paillettes(17, 7) * .86 + paillettes(9, 8) * .30 + .05
gx, gy, d = relief(M7, 34, 7); v = v * (1 + .9 * np.clip(-(gx * .8 + gy), -.8, .9)) + .30 * np.clip(-(gx * .7 + gy), 0, 1) ** 2
v *= .86 + .30 * np.cos((X * 2.2 + Y * 1.4) * 6.0)
o = o * (1 - .65 * g(np.roll(M7, (30, 18), (0, 1)), 30)[..., None])
o = screen(o, C(255, 170, 50) * (g(M7, 120) * .55 + g(M7, 36) * .28)[..., None])
o = o * (1 - M7[..., None]) + or_(np.clip(v, 0, 1.25)) * M7[..., None]

# --- rouleau : le 6 s'en va, le 8 attend (flou directionnel vertical) ---
grain = paillettes(17, 9)
for c, y, amt, n, fade in (('6', DY - DH - 50, .85, 84, ramp(Y, -.06, .20)), ('8', DY + DH + 50, .55, 100, 1 - ramp(Y, .68, .97))):
    a = digit(c, 3, y) if y >= 0 else np.vstack([digit(c, 3, 0)[-y:], np.zeros((-y, W), np.float32)])
    b = g(motion(a, n, 90), 2); tex = g(motion(grain, n, 90), 1.5); aa = b[..., None] * fade * amt
    o = o * (1 - aa) + or_(np.clip(tex * 1.25 - .02, 0, 1)) * .85 * aa

# --- la personne sort des chiffres ---
halo = np.clip(g(P[..., 0], 26) - P[..., 0], 0, 1)[..., None]; o = screen(o, C(255, 214, 130) * halo * .16)
cor = np.clip(clarte(im, .6) * 1.15, 0, 1); rim = np.clip(P[..., 0] - np.roll(P[..., 0], (5, -7), (0, 1)), 0, 1)[..., None]
o = o * (1 - P) + screen(cor, C(255, 190, 90) * rim * .45) * P

# --- éclats, pluie de paillettes à trois profondeurs, bokeh ---
lum = np.zeros((H, W), np.float32); calm = 1 - .92 * np.clip(ramp(Y, .70, .74) * (1 - ramp(X, .66, .74)) + (1 - ramp(Y, .27, .30)) * (1 - ramp(X, .66, .72)), 0, 1)[..., 0]
def pluie(n, r0, r1, blur, mv, amp, spread):
    a = np.zeros((H, W), np.float32)
    for _ in range(n):
        x = rng.normal(.84, spread) * W; y = rng.uniform(.0, 1) * H; q = rng.uniform(r0, r1); an = rng.uniform(0, 180)
        cv2.ellipse(a, (int(x), int(y)), (max(1, int(q)), max(1, int(q * rng.uniform(.35, 1)))), an, 0, 360, float(rng.uniform(.35, 1)), -1, cv2.LINE_AA)
    if blur: a = g(a, blur)
    if mv: a = motion(a, mv, 78)
    return a * amp
fin = pluie(1500, 1, 4, 0, 0, .95, .26); moy = pluie(170, 5, 12, 2.2, 34, 1.3, .27); pres = pluie(16, 24, 46, 13, 90, .62, .26)
bok = np.zeros((H, W), np.float32)
for _ in range(34): cv2.circle(bok, (int(rng.uniform(0, 1) * W), int(rng.uniform(0, .62) * H)), int(rng.uniform(22, 74)), float(rng.uniform(.06, .22)), -1, cv2.LINE_AA)
prot = 1 - .85 * g(P[..., 0], 10)
o = screen(o, C(255, 190, 80) * (g(bok, 5) * (1 - np.clip(M202 + M7, 0, 1)) * calm)[..., None])
for a, c in ((fin, C(255, 226, 150)), (moy, C(255, 200, 92)), (pres, C(255, 186, 74))): o = screen(o, c * (a * calm * prot)[..., None])
st = np.zeros((H, W), np.float32)
for px, py, L_ in ((.795, .325, 150), (.925, .322, 95), (.868, .47, 120), (.835, .60, 80), (.90, .395, 60)):
    dx, dy = np.abs(xx - px * W), np.abs(yy - py * H); st += np.exp(-dx / L_ * 3.2) * np.exp(-(dy / 2.6) ** 2) + np.exp(-dy / L_ * 3.2) * np.exp(-(dx / 2.6) ** 2) + np.exp(-(dx ** 2 + dy ** 2) / (L_ * .13) ** 2)
o = screen(o, C(255, 244, 214) * np.clip(st, 0, 1)[..., None]); o = screen(o, C(255, 190, 90) * g(np.clip(st, 0, 1), 16)[..., None] * .8)
o = o * (1 - .62 * ramp(Y, .70, .82) * (1 - ramp(X, .62, .80)))
o += rng.normal(0, .009, (H, W, 1)); cv2.imwrite(D + '/fond.jpg', (np.clip(o, 0, 1) * 255).astype(np.uint8), [1, 93])
