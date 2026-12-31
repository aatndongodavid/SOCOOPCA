"""« 2027 », version huile : l'entonnoir (vraie photo) forme le 0. usage : python3 composer-huile.py"""
import os, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); W, H = 2160, 2700
rng = np.random.default_rng(5); g = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)
C = lambda r, v, b: np.float32([b, v, r]) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = xx / W, yy / H
sat = lambda im, k: (lambda L: np.clip(L + (im - L) * k, 0, 1))(im.mean(2, keepdims=True))
def motion(im, n, deg):
    n |= 1; k = np.zeros((n, n), np.float32); c = n // 2; a = np.deg2rad(deg); p = (round(np.cos(a) * c), round(-np.sin(a) * c))
    cv2.line(k, (c - p[0], c - p[1]), (c + p[0], c + p[1]), 1, 2, cv2.LINE_AA); return cv2.filter2D(im, -1, k / k.sum())
def clarte(im, a): L = im.mean(2); d = L - g(L, 30); return np.clip(im + (a * d * (1 - np.abs(2 * L - 1) ** 2))[..., None], 0, 1)

# --- détourage de la vraie photo ---
s = cv2.imread(D + '/../../src/assets/photo-6.jpg').astype(np.float32) / 255
Z, CX, CY = 2.16, 862, 1500; T = np.float32([[Z, 0, CX - 400 * Z], [0, Z, CY - 808 * Z]])
warp = lambda a, m=cv2.BORDER_CONSTANT: cv2.warpAffine(a, T, (W, H), flags=cv2.INTER_CUBIC, borderMode=m)
im = warp(s, cv2.BORDER_REPLICATE)
big = cv2.resize(s, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC); B_, G_, R_ = cv2.split(g(big, 1.2)); E = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
def zone(p): z_ = np.zeros(big.shape[:2], np.uint8); cv2.fillPoly(z_, [np.int32(np.float32(p) * 3)], 1); return z_
rouge = ((R_ > .42) & (R_ > 1.45 * G_) & (R_ > 2.0 * B_)) | ((R_ > .62) & (R_ > 1.15 * G_) & (R_ > 1.8 * B_)); clair = R_ + G_ + B_ > 1.15
coulee = zone([(552,225),(640,250),(668,305),(620,430),(560,570),(520,670),(480,760),(440,760),(450,680),(470,590),(500,480),(542,340)])
haut = zone([(562,228),(630,258),(650,300),(600,345),(562,330)])
ent = zone([(400 + 176 * np.cos(t), 808 + 161 * np.sin(t)) for t in np.linspace(0, 6.283, 120)])
m = (((rouge > 0) & (coulee | ent > 0)) | (clair & (haut > 0))).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, E(31))
m = cv2.morphologyEx(m, cv2.MORPH_OPEN, E(35)) | (cv2.morphologyEx(m, cv2.MORPH_OPEN, E(7)) & (haut > 0))
c, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); m = cv2.drawContours(np.zeros_like(m), [max(c, key=cv2.contourArea)], -1, 1, -1)
m = cv2.erode(m, E(9))
br = zone([(-9,919),(25,925),(50,932),(75,939),(100,945),(125,949),(150,949),(175,945),(200,940),(225,933),(250,931),(256,921),(268,913),(280,893),(288,883),(296,880),(304,884),(307,894),(305,915),(300,930),(296,940),(330,955),(400,964),(402,978),(396,1000),(384,1018),(372,1036),(362,1046),(340,1047),(315,1051),(296,1059),(278,1072),(250,1079),(174,1084),(130,1104),(85,1132),(40,1164),(-9,1196)])
trou = zone([(19,1002),(60,1003),(100,1006),(119,1008),(100,1026),(76,1046),(50,1071),(41,1060),(30,1036)])
br = ((br > 0) & (trou == 0) & ~((B_ > R_ * .98) & (B_ > .22))).astype(np.uint8); br = cv2.erode(cv2.morphologyEx(cv2.morphologyEx(br, cv2.MORPH_OPEN, E(9)), cv2.MORPH_CLOSE, E(7)), E(5))
pot = zone([(558,0),(549,60),(547,120),(550,172),(561,222),(585,248),(620,270),(655,291),(686,298),(760,248),(850,182),(960,108),(960,-9),(556,-9)])
sm = lambda v, q=2.4: cv2.resize(g(v.astype(np.float32), q), s.shape[1::-1], interpolation=cv2.INTER_AREA)
Zp = 2.46; Tp = np.float32([[Zp, 0, 1300 - 606 * Zp], [0, Zp, 402 - 258 * Zp]])   # marmite légèrement avancée : raccord avec le filet
wp = lambda a: cv2.warpAffine(a, Tp, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
Mh, Mb, Mp = np.clip(warp(sm(m)), 0, 1), np.clip(warp(sm(br, 3)), 0, 1), np.clip(wp(sm(pot)), 0, 1)
sp = s.copy(); bec = g(cv2.fillPoly(np.zeros(s.shape[:2], np.float32), [np.int32([(540,195),(600,195),(672,262),(672,320),(540,320)])], 1), 4)[..., None]
imp = wp(sp * (1 - bec) + np.float32([.035, .04, .05]) * bec)      # reflets du bec neutralisés
def propre(a, M):                        # suppression de la frange : la couleur du bord vient de l'intérieur
    i = (M > .985).astype(np.float32); q = g(a * i[..., None], 5) / np.maximum(g(i, 5), 1e-3)[..., None]; t = np.clip((1 - M) * 3, 0, 1)[..., None]; return a * (1 - t) + q * t

# --- fond ivoire, lumière douce et ombre de palmes (vraie photo, seuil + flou gaussien) ---
o = np.ones((H, W, 3), np.float32) * C(250, 244, 230)
o *= (1.03 - .13 * np.clip(np.hypot((X - .30) / .95, (Y - .30) / .95), 0, 1.3) ** 2)[..., None]
r = cv2.imread(D + '/../calques-semaine/source-recolte.jpg').astype(np.float32)[:520] / 255
pal = cv2.resize(1 - np.clip((r.mean(2) - .35) / .35, 0, 1), (W + 300, int(520 * (W + 300) / 808)), interpolation=cv2.INTER_CUBIC)[:, ::-1]
pal = g(motion(pal, 34, 30), 9); omb = np.zeros((H, W), np.float32); hh = min(H, pal.shape[0]); omb[-hh:] = pal[:hh, :W][::-1]
omb = omb * np.clip((Y - .48) / .30, 0, 1); o *= 1 - (1 - C(196, 178, 140)) [None, None] * (omb * .34)[..., None]

# --- chiffres 2 · 2 · 7 : masque d'écrêtage rempli d'huile, relief liquide ---
F = ImageFont.truetype(D + '/../polices/anton.ttf', 1000)
def digit(ch, x, y, w, h):
    a = Image.new('L', (1400, 1600)); ImageDraw.Draw(a).text((300, 100), ch, 255, F); a = a.crop(a.getbbox()).resize((w, h), Image.LANCZOS)
    c_ = Image.new('L', (W, H)); c_.paste(a, (x, y)); return np.asarray(c_, np.float32) / 255
DW, DH, DY = 384, 812, 950
N = np.clip(digit('2', 72, DY, DW, DH) + digit('2', 1268, DY, DW, DH) + digit('7', 1676, DY, DW + 28, DH), 0, 1)
def ombre(o, M, dx, dy, bl, a): return o * (1 - (1 - C(120, 60, 36)) [None, None] * (g(np.roll(M, (dy, dx), (0, 1)), bl) * a)[..., None])
o = ombre(o, N, 34, 46, 34, .50); o = ombre(o, N, 8, 12, 7, .35)
d = cv2.distanceTransform((N > .5).astype(np.uint8), cv2.DIST_L2, 5); hg = g(np.sqrt(np.clip(1 - (1 - np.minimum(d, 84) / 84) ** 2, 0, 1)) * 60, 15)
gx, gy = cv2.Sobel(hg, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(hg, cv2.CV_32F, 0, 1, ksize=3) / 8
nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); lx, ly, lz = -.45, -.62, .64; dif = np.clip((-gx * lx - gy * ly + lz) * nz, 0, 1)
hv = np.float32([lx, ly, lz + 1]); hv /= np.linalg.norm(hv); spec = np.clip((-gx * hv[0] - gy * hv[1] + hv[2]) * nz, 0, 1) ** 46
base = C(222, 26, 6) * (1 - ((Y - .35) / .33)[..., None] * .20) + C(60, 22, 0) * np.clip(.5 + .5 * np.sin(X * 9 + Y * 14 + np.sin(Y * 23) * .8), 0, 1)[..., None] ** 3 * .8
liq = np.clip(base * (.42 + .80 * dif)[..., None], 0, 1); reb = np.clip(gy * .7 + gx * .4, 0, 1) * np.clip(1 - np.abs(d - 16) / 14, 0, 1)
liq = 1 - (1 - liq) * (1 - C(255, 226, 200) * (spec * .70)[..., None]) * (1 - C(255, 120, 30) * (g(reb, 4) * .55)[..., None])
o = o * (1 - N[..., None]) + liq * N[..., None]

# --- photo : ombres portées, marmite, coulée, entonnoir, main ---
tout = np.clip(Mh + Mb + Mp, 0, 1); o = ombre(o, np.clip(Mh + Mb, 0, 1), 40, 54, 36, .55); o = ombre(o, tout, 10, 14, 9, .30)
net = np.clip(im + .45 * (im - g(im, 4)), 0, 1)
P = np.clip(sat(clarte(imp, .5), .4) * C(265, 250, 238) * 1.25 + .012, 0, 1); P = propre(P, Mp); o = o * (1 - Mp[..., None]) + P * Mp[..., None]
Bm = propre(np.clip(clarte(net, .30) ** .80 * C(268, 252, 236), 0, 1), Mb); o = o * (1 - Mb[..., None]) + Bm * Mb[..., None]
Hh = np.clip(sat(net, .97) * np.float32([.8, 1.05, .98]), 0, 1); Hh = propre(Hh, Mh)
mn = Hh.min(2); pale = g(np.clip((mn - .22) / .25, 0, 1) * (Y < .24), 2)[..., None]; Hh = Hh * (1 - pale) + np.clip(Hh.mean(2, keepdims=True) * C(330, 214, 120), 0, 1) * pale  # reflets réchauffés
o = o * (1 - .55 * (g(np.roll(Mh, (-6, 0), (0, 1)), 14) * Mp)[..., None]); o = o * (1 - Mh[..., None]) + Hh * Mh[..., None]
pouce = Mb * np.clip(warp(g(cv2.fillPoly(np.zeros(s.shape[:2], np.float32), [np.int32([(236,930),(276,880),(308,880),(306,948),(290,985),(236,985)])], 1), 1)), 0, 1)
o = o * (1 - pouce[..., None]) + Bm * pouce[..., None]

# --- gouttes d'huile en mouvement (flou directionnel) et poussière d'or ---
gt = np.zeros((H, W), np.float32)
for x, y, q in ((1210,560,9),(1130,930,8),(1190,1010,5),(1010,560,6),(1330,820,5),(950,820,5)): cv2.ellipse(gt, (x, y), (q, int(q * 1.7)), 18, 0, 360, 1, -1, cv2.LINE_AA)
gt = np.clip(motion(gt, 22, 72) * 1.5, 0, 1); o = o * (1 - gt[..., None]) + C(214, 34, 8) * gt[..., None]
for n_, q0, q1, bl, mv, a in ((420, 1.5, 4, .6, 0, .85), (46, 6, 12, 3, 40, .8), (9, 22, 38, 15, 70, .55)):
    p = np.zeros((H, W), np.float32)
    for _ in range(n_):
        x, y = rng.normal(.80, .17) * W, rng.beta(1.6, 2.2) * H * .95; q = rng.uniform(q0, q1); cv2.ellipse(p, (int(x), int(y)), (max(1, int(q)), max(1, int(q * rng.uniform(.4, 1)))), rng.uniform(0, 180), 0, 360, float(rng.uniform(.5, 1)), -1, cv2.LINE_AA)
    p = g(p, bl); p = motion(p, mv, 74) if mv else p; p = np.clip(p * a, 0, 1)[..., None] * (1 - np.clip(g(tout, 3) + N, 0, 1))[..., None]; o = o * (1 - p) + C(222, 160, 42) * p
o += rng.normal(0, .007, (H, W, 1)); cv2.imwrite(D + '/fond-huile.jpg', (np.clip(o, 0, 1) * 255).astype(np.uint8), [1, 94])
