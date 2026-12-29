"""Calques du visuel « De la graine à l'huile rouge ». usage : python3 preparer.py"""
import os, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); A = D + '/../../src/assets/'; Q = D + '/../calques-semaine/source-'
W, H = 2160, 2700; g = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)
load = lambda p: cv2.imread(p).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X, Y = xx / W, yy / H
ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)[..., None]
sharpen = lambda im, a: np.clip(im + a * (im - g(im, 4)) + .2 * (im - g(im, 14)), 0, 1)
def motion(im, n, deg):
    n |= 1; k = np.zeros((n, n), np.float32); c = n // 2; a = np.deg2rad(deg); p = (round(np.cos(a) * c), round(-np.sin(a) * c))
    cv2.line(k, (c - p[0], c - p[1]), (c + p[0], c + p[1]), 1, 2, cv2.LINE_AA); k = g(k, 1.5); return cv2.filter2D(im, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)
def sat(im, s): L = im.mean(2, keepdims=True); return np.clip(L + (im - L) * s, 0, 1)

s = load(A + 'photo-6.jpg'); x0, y0, w = -150, 95, 1040; z = W / w; T = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
im = cv2.warpAffine(s, T, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
big = cv2.resize(s, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC); B_, G_, R_ = cv2.split(g(big, 1.2)); E = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
def zone(pts):
    z_ = np.zeros(big.shape[:2], np.uint8); cv2.fillPoly(z_, [np.int32(np.float32(pts) * 3)], 1); return z_
rouge = ((R_ > .42) & (R_ > 1.45 * G_) & (R_ > 2.0 * B_)) | ((R_ > .62) & (R_ > 1.15 * G_) & (R_ > 1.8 * B_))
clair = (R_ + G_ + B_ > 1.15)                                       # reflets clairs en haut de la coulée
coulee = zone([(552,225),(640,250),(668,305),(620,430),(560,570),(520,670),(480,760),(440,760),(450,680),(470,590),(500,480),(542,340)])
haut = zone([(562,228),(630,258),(650,300),(600,345),(562,330)])
entonnoir = zone([(400 + 176 * np.cos(t), 808 + 161 * np.sin(t)) for t in np.linspace(0, 6.283, 90)])
m = (((rouge > 0) & (coulee | entonnoir > 0)) | (clair & (haut > 0))).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, E(31)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, E(35)) | (cv2.morphologyEx(m, cv2.MORPH_OPEN, E(7)) & (haut > 0))
c, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); m = cv2.drawContours(np.zeros_like(m), [max(c, key=cv2.contourArea)], -1, 1, -1)
main = zone([(0,918),(170,938),(238,928),(278,880),(306,882),(302,945),(330,966),(400,968),(372,1042),(300,1052),(170,1040),(70,1105),(0,1165)])
peau = cv2.morphologyEx(((R_ > B_ * 1.12) & (main > 0)).astype(np.uint8), cv2.MORPH_CLOSE, E(21))
marmite = zone([(556,0),(547,90),(549,170),(562,222),(600,258),(655,290),(684,297),(960,120),(960,0)])
sm = lambda v: cv2.resize(g(v.astype(np.float32), 2.2), s.shape[1::-1], interpolation=cv2.INTER_AREA)
pot = np.clip(cv2.warpAffine(sm(marmite), T, (W, H), flags=cv2.INTER_CUBIC), 0, 1)[..., None]
m = np.maximum(sm(m), sm(peau) * np.clip((np.arange(s.shape[1]) - 5) / 150, 0, 1))
M = np.clip(cv2.warpAffine(m, T, (W, H), flags=cv2.INTER_CUBIC), 0, 1)[..., None]
# fond : flou gaussien, puis flou directionnel dans le sens de la coulée
h = 1 - np.clip(g(M[..., 0], 8) * 1.6, 0, 1); fill = g(im * h[..., None], 22) / np.maximum(g(h, 22), 1e-3)[..., None]
near = g(im * h[..., None], 7) / np.maximum(g(h, 7), 1e-3)[..., None]
base = np.where(h[..., None] > .5, im, fill); mo = g(motion(base, 260, 72), 4)
b = fill * .35 + mo * .65; t = ramp(X, .74, .60) * 0 + ramp(X, .62, .78) * ramp(Y, .30, .42); b = b * (1 - t) + near * t
b = sat(b, .45) * np.float32([.62, .78, 1.0]) * .95                     # bidons bleus neutralisés, ambiance chaude
f = sat(sharpen(im, .5), .96) * np.float32([.80, 1.0, 1.0])
b = b * (1 - pot) + np.clip(sat(im, .5) * np.float32([.75, .9, 1.1]) * 1.25, 0, 1) * pot
o = b * (1 - M) + np.clip(f, 0, 1) * M
glow = g(np.clip(f, 0, 1) * M, 60) * np.float32([.2, .55, 1.0]); o = 1 - (1 - o) * (1 - np.clip(glow * .30, 0, 1) * (1 - M * .8))
o += np.random.default_rng(1).normal(0, .010, (H, W, 1))
cv2.imwrite(D + '/fond-huile.jpg', (np.clip(o, 0, 1) * 255).astype(np.uint8), [1, 91])

def card(im, x, y, w, n, gain=1.0, h=520, wd=452):
    c = im[y:y + round(w * h / wd), x:x + w]; c = cv2.resize(c, (wd, h), interpolation=cv2.INTER_AREA if w > wd else cv2.INTER_CUBIC)
    c = sat(np.clip(c + .5 * (c - g(c, 1.6)), 0, 1), 1.05) * np.float32([.88, 1.0, 1.05]) * gain
    cv2.imwrite(f'{D}/{n}.jpg', (np.clip(c, 0, 1) * 255).astype(np.uint8), [1, 92])
card(load(A + 'photo-7.jpg'), 215, 70, 430, '1-graine', 1.05)
card(load(Q + 'pepiniere.jpg'), 330, 520, 440, '2-pepiniere', 1.1)
p = load(Q + 'palmeraie.jpg'); R = cv2.getRotationMatrix2D((480, 640), 18, 1); R[:, 2] += [174, 117]
card(cv2.warpAffine(p, R, (1308, 1514), flags=cv2.INTER_CUBIC), 330, 480, 520, '3-palmeraie', 1.1)
card(load(Q + 'recolte.jpg'), 262, 730, 268, '4-recolte', 1.45)
