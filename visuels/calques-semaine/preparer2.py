"""Calques de la série 2 (palmeraie, cueillette, mains). usage : python3 preparer2.py"""
import os, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); W, H = 2160, 2700
rng = np.random.default_rng(4)
load = lambda n: cv2.imread(f'{D}/source-{n}.jpg').astype(np.float32) / 255
g = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)
R = cv2.BORDER_REFLECT_101
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = xx / W, yy / H
ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)[..., None]
sharpen = lambda im, a=.6: np.clip(im + a * (im - g(im, 5)) + .25 * (im - g(im, 14)), 0, 1)
screen = lambda im, c: 1 - (1 - im) * (1 - np.clip(c, 0, 1))
def motion(im, n, deg):
    n |= 1; k = np.zeros((n, n), np.float32); c = n // 2; a = np.deg2rad(deg)
    p = (round(np.cos(a) * c), round(-np.sin(a) * c)); cv2.line(k, (c - p[0], c - p[1]), (c + p[0], c + p[1]), 1, 2, cv2.LINE_AA)
    return cv2.filter2D(im, -1, g(k, 1.5) / g(k, 1.5).sum(), borderType=cv2.BORDER_REFLECT)
def view(im, x, y, w, pre=None, mode=R):
    s = W / w; M = np.float32([[s, 0, -x * s], [0, s, -y * s], [0, 0, 1]])
    if pre is not None: M = M @ np.vstack([pre, [0, 0, 1]])
    return cv2.warpAffine(im, np.float32(M[:2]), (W, H), flags=cv2.INTER_CUBIC, borderMode=mode)
def cut(im, poly, inner=5, outer=3):
    f = np.zeros(im.shape[:2], np.uint8); cv2.fillPoly(f, [np.int32(poly)], 1); k = np.ones((3, 3), np.uint8)
    m = np.full_like(f, cv2.GC_BGD); m[cv2.dilate(f, k, iterations=outer) > 0] = 2; m[f > 0] = 3; m[cv2.erode(f, k, iterations=inner) > 0] = 1
    cv2.grabCut((im * 255).astype(np.uint8), m, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    return cv2.morphologyEx(((m == 1) | (m == 3)).astype(np.float32), cv2.MORPH_CLOSE, k)
def without(im, M, s):
    """flou gaussien du fond sans bavure du sujet"""
    h = 1 - np.clip(g(M, 8) * 1.6, 0, 1); return g(im * h[..., None], s) / np.maximum(g(h, s), 1e-3)[..., None]
def save(im, n):
    im = im + rng.normal(0, .010, (H, W, 1)); cv2.imwrite(f'{D}/{n}.jpg', (np.clip(im, 0, 1) * 255).astype(np.uint8), [1, 90])
def saveA(im, a, n): cv2.imwrite(f'{D}/{n}.webp', (np.dstack([np.clip(im, 0, 1), np.clip(a, 0, 1)]) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])
BGR = lambda r, v, b: np.float32([b, v, r])

# ---- C. Palmeraie : photo redressée de 18°, rayons de lumière (flou directionnel radial) ----
s = load('palmeraie'); h0, w0 = s.shape[:2]
P = cv2.getRotationMatrix2D((w0 / 2, h0 / 2), 18, 1); P[:, 2] += [(1308.6 - w0) / 2, (1514 - h0) / 2]
V = (195, 372, 803); im = view(s, *V, P)
per = np.float32([(432,622),(462,622),(466,665),(468,700),(440,745),(425,775),(385,825),(372,880),(335,882),(340,838),(326,832),(345,785),(372,745),(385,690),(400,650),(430,650)])
M = np.clip(view(g(cut(s, per, 4, 4), .7), *V, P, cv2.BORDER_CONSTANT), 0, 1)
o = sharpen(im, .5)
for a, b, sg in ((.40, .26, 7), (.26, .06, 20)):
    t = ramp(Y, a, b); o = o * (1 - t) + without(im, M, sg) * t
t = ramp(Y, .72, .90); o = o * (1 - t) + g(motion(im, 150, 8), 6) * t
t = np.clip(ramp(np.abs(X - .5), .30, .50), 0, 1) * (1 - ramp(Y, .1, .0)); o = o * (1 - t * .8) + g(im, 12) * t * .8
L = o.mean(2, keepdims=True); w = ramp(L[..., 0], .4, .95) * .6
o = o * (1 - w) + L * BGR(1.12, .90, .50) * w; o = np.clip(o * BGR(1.0, .96, .74), 0, 1) ** 1.35
o = o * (1 - M[..., None]) + np.clip(sharpen(im, .6) * 1.1, 0, 1) * M[..., None]
sx, sy = 1.02 * W, .02 * H
hl = np.clip((g(im, 3).mean(2) - .50) * 2.4, 0, 1) * (Y < .5); rays = hl.copy(); cur = cv2.resize(hl, (W // 4, H // 4)); acc = np.zeros_like(cur)
for i in range(70):
    z = 1 + i * .022; acc += cv2.warpAffine(cur, np.float32([[z, 0, sx / 4 * (1 - z)], [0, z, sy / 4 * (1 - z)]]), cur.shape[::-1]) * (1 - i / 75)
rays = cv2.resize(acc / acc.max(), (W, H))[..., None]
d = np.hypot((X - 1.0) / .75, (Y - .04) / .55)
glow = np.exp(-d ** 2)[..., None]
mist = np.exp(-((Y - .40) / .075) ** 2)[..., None] * .26
o = screen(o, BGR(1, .80, .42) * (rays * .40 + glow * .80) * (1 - M[..., None] * .75)); o = screen(o, BGR(1, .88, .62) * mist * (1 - M[..., None] * .8))
save(o, 'fond-palmeraie')

# ---- D. Cueillette : fond flou + sujet détouré séparé (la forme dorée passe derrière) ----
s = load('cueillette')
body = np.float32([(0,152),(35,158),(110,125),(150,95),(172,40),(185,0),(455,0),(472,60),(468,110),(462,165),(442,208),(455,232),(405,275),(398,290),(372,296),(358,322),(330,336),(318,338),(345,390),(353,430),(345,500),(328,560),(326,598),(365,600),(385,570),(400,540),(440,505),(470,492),(520,500),(560,535),(600,560),(640,545),(655,575),(640,610),(680,640),(640,662),(700,668),(809,672),(809,1079),(585,1079),(600,960),(618,850),(600,770),(575,830),(520,800),(440,850),(400,860),(385,790),(340,775),(300,762),(235,738),(238,830),(200,968),(100,965),(60,970),(0,1010)])
V = (0, 0, 980); im = view(s, *V)
m = cut(s, body, 7, 5); m[:, :3] = m[:, 3:4]
M = np.clip(view(g(m, .8), *V, None, cv2.BORDER_CONSTANT), 0, 1)
Mb = np.clip(view(g(m, .8), *V), 0, 1); hs = cv2.resize(1 - np.clip(g(Mb, 8) * 1.6, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA); js = cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
fill = None  # fond reconstitué derrière le sujet, du plus large au plus fin
for sg in (90, 45, 22, 10, 4):
    n = g(hs, sg); c = g(js * hs[..., None], sg) / np.maximum(n, 1e-4)[..., None]; a = np.clip(n * 3 - .3, 0, 1)[..., None]
    fill = c if fill is None else fill * (1 - a) + c * a
a = np.clip(g(Mb, 10) * 2, 0, 1)[..., None]; full = im * (1 - a) + cv2.resize(fill, (W, H), interpolation=cv2.INTER_CUBIC) * a
b = g(full, 26); t = ramp(Y, .45, .75); b = b * (1 - t) + g(motion(full, 210, 38), 4) * t
L = b.mean(2, keepdims=True); w = ramp(L[..., 0], .3, .95) * .7; b = b * (1 - w) + L * BGR(1.12, .98, .68) * w
save(screen(b, BGR(1, .82, .4) * np.exp(-(((X - .95) / .7) ** 2 + ((Y - .05) / .5) ** 2))[..., None] * .55), 'fond-cueillette')
f = sharpen(im, .4) * BGR(1.07, 1.02, .94); e = np.clip(M - g(M, 26), 0, 1)[..., None] * ramp(X, .25, .55)
f = screen(f, BGR(1, .8, .45) * e * .55)
q = np.dstack([f * M[..., None], M]); qb = motion(g(q, 4), 170, 38); t = ramp(X, .66, .80) * ramp(Y, .52, .58)  # fanes en flou directionnel
q = q * (1 - t) + qb * t; q *= 1 - ramp(X, .74, .815) * ramp(Y, .50, .56)
saveA(q[..., :3] / np.maximum(q[..., 3:], 1e-3), q[..., 3], 'sujet-cueillette')

# ---- E. Mains : profondeur de champ autour du bouquet, ciel fondu au blanc (fait en CSS) ----
s = load('mains'); V = (-120, 0, 930); im = view(s, *V)
hold = np.float32([(125,510),(180,440),(270,425),(340,450),(400,415),(460,425),(520,470),(560,500),(612,580),(600,640),(585,700),(520,735),(470,770),(435,830),(432,880),(385,905),(345,955),(300,955),(240,900),(235,830),(200,780),(130,730),(90,640)])
k = np.zeros(s.shape[:2], np.float32); cv2.fillPoly(k, [np.int32(hold)], 1)
M = np.clip(view(g(cv2.dilate(k, np.ones((3, 3))), 9), *V, None, cv2.BORDER_CONSTANT), 0, 1)[..., None]
b = g(im, 20); t = ramp(np.abs(X - .5), .20, .42) * ramp(Y, .30, .42); b = b * (1 - t) + g(motion(im, 230, 14), 4) * t
o = np.clip(b * 1.12, 0, 1) * (1 - M) + np.clip(sharpen(im, 1.0) * 1.10, 0, 1) * M
o = o * BGR(1.06, 1.03, .86)
save(screen(o, BGR(1, .92, .35) * np.exp(-(((X - .62) / .34) ** 2 + ((Y - .42) / .14) ** 2))[..., None] * .22), 'fond-mains')
