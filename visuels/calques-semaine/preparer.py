"""Prépare les calques des visuels « Bon début de semaine ».
usage : python3 preparer.py <photo-camion.jpg> <photo-pepiniere.jpg>"""
import sys, os, cv2, numpy as np
OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 2160, 2700
rng = np.random.default_rng(3)
load = lambda p: cv2.imread(p).astype(np.float32) / 255
g = lambda im, s: cv2.GaussianBlur(im, (0, 0), s)

def motion(im, length, deg):
    """flou directionnel (noyau linéaire adouci)"""
    n = int(length) | 1
    k = np.zeros((n, n), np.float32); c = n // 2
    a = np.deg2rad(deg); dx, dy = np.cos(a) * c, -np.sin(a) * c
    cv2.line(k, (round(c - dx), round(c - dy)), (round(c + dx), round(c + dy)), 1, 2, cv2.LINE_AA)
    k *= g(np.pad(np.ones((n // 2 | 1,) * 2, np.float32), (n - (n // 2 | 1)) // 2 + 1), n / 6)[:n, :n] + .15
    return cv2.filter2D(im, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)

def crop(im, x, y, w):
    h = w * H / W
    M = np.float32([[W / w, 0, -x * W / w], [0, H / h, -y * H / h]])
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

def sharpen(im, a=.9): return np.clip(im + a * (im - g(im, 5)) + .35 * (im - g(im, 14)), 0, 1)

def grade(im, warm):
    """étalonnage heure dorée : hautes lumières ambrées, ombres vert-brun"""
    L = im.mean(2, keepdims=True)
    hi = np.clip((L - .35) / .6, 0, 1) * warm
    gold = np.float32([.30, .70, 1.0])
    im = im * (1 - hi) + (L * gold * 1.02) * hi
    im = im * np.float32([.82, .97, 1.08])
    return np.clip(im, 0, 1) ** 1.08

def leaf(src, pts, name, ang, h, blur, mlen, mdeg):
    p = np.float32(pts); x0, y0 = p.min(0) - 6; x1, y1 = p.max(0) + 6
    s = h / (y1 - y0); w = int((x1 - x0) * s); M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
    im = cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_CUBIC)
    q = (p - [x0, y0]) * s; n = len(q); dense = []
    for i in range(n):  # contour lissé (Catmull-Rom), pointe conservée
        a, b, c, d = q[i - 1], q[i], q[(i + 1) % n], q[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False):
            dense.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    m = np.zeros((h, w), np.float32); cv2.fillPoly(m, [np.int32(dense)], 1)
    m = g(m, h / 220)[..., None]
    im = sharpen(np.clip(im * np.float32([1.15, 1.0, 1.25]), 0, 1), .4)
    D = int(np.hypot(w, h) + 2 * mlen + 8 * blur); R = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1)
    R[:, 2] += [D / 2 - w / 2, D / 2 - h / 2]
    rgba = cv2.warpAffine(np.dstack([im * m, m]), R, (D, D), flags=cv2.INTER_CUBIC)
    if blur: rgba = g(rgba, blur)
    if mlen: rgba = motion(rgba, mlen, mdeg)
    al = np.clip(rgba[..., 3:], 0, 1); col = np.clip(rgba[..., :3] / np.maximum(al, 1e-3), 0, 1)
    cv2.imwrite(f'{OUT}/{name}.webp', (np.dstack([col, al]) * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])

def save(im, name):
    im = im + rng.normal(0, .014, im.shape[:2])[..., None]
    cv2.imwrite(f'{OUT}/{name}.jpg', (np.clip(im, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])

truck, nurs = load(sys.argv[1]), load(sys.argv[2])
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); yy /= H; xx /= W

# ---------- A. Récolte ----------
poly = np.float32([(247,432),(250,372),(305,300),(345,235),(405,178),(520,176),(622,183),(690,245),(722,305),(752,370),(790,440),(788,850),(748,862),(742,1002),(188,1002),(192,820),(232,430)]) / 2.5 + [200, 680]
m8 = np.full(truck.shape[:2], cv2.GC_BGD, np.uint8)
f = np.zeros_like(m8); cv2.fillPoly(f, [np.int32(poly)], 1); k = np.ones((3, 3), np.uint8)
m8[cv2.dilate(f, k, iterations=3) > 0] = cv2.GC_PR_BGD; m8[f > 0] = cv2.GC_PR_FGD; m8[cv2.erode(f, k, iterations=5) > 0] = cv2.GC_FGD
cv2.grabCut((truck * 255).astype(np.uint8), m8, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
m = ((m8 == 1) | (m8 == 3)).astype(np.float32)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k, iterations=2)
C = (35, 445, 530)
M = np.clip(crop(g(m, .8), *C), 0, 1)[..., None]
im = crop(truck, *C)
hole = 1 - np.clip(g(M[..., 0], 8) * 1.6, 0, 1)[..., None]
fill = lambda s: g(im * hole, s) / np.maximum(g(hole[..., 0], s), 1e-3)[..., None]
near, far = fill(9), fill(30)                         # flou gaussien, plus fort vers le haut
base = np.where(hole > .5, im, far)
speed = g(motion(base, 230, 0), 3)                    # flou directionnel : le décor file
t = np.clip((.50 - yy) / .42, 0, 1)[..., None]
bg = near * (1 - t) + far * t
e = np.clip((yy - .50) / .16, 0, 1)[..., None]
bg = bg * (1 - e) + speed * e
fg = sharpen(im, .8); fg = np.clip(fg * 1.55, 0, 1) ** .92
A = grade(np.clip(bg * 1.45, 0, 1), .95) * (1 - M) + grade(fg, .35) * M
sun = np.exp(-(((xx - .95) / .62) ** 2 + ((yy - .20) / .36) ** 2))[..., None]
A = 1 - (1 - A) * (1 - sun * np.float32([.10, .50, .92]) * .85)
save(A, 'fond-recolte')

# ---------- B. Pépinière ----------
C = (0, 69, 809); im = crop(nurs, *C); sh = sharpen(im, .7)
out = sh.copy()
for y0, y1, s in ((.50, .36, 7), (.38, .20, 22)):
    a = np.clip((y0 - yy) / (y0 - y1), 0, 1)[..., None]; out = out * (1 - a) + g(im, s) * a
a = np.clip((yy - .80) / .16, 0, 1)[..., None]; out = out * (1 - a) + g(im, 14) * a
s = np.clip((np.abs(xx - .56) - .30) / .22, 0, 1)[..., None] * np.clip((yy - .33) / .12, 0, 1)[..., None]
out = out * (1 - s) + g(motion(im, 190, 62), 2) * s   # flou directionnel sur les bords
B = grade(out, .8)
sun = np.exp(-(((xx - .85) / .6) ** 2 + ((yy - .04) / .30) ** 2))[..., None]
B = 1 - (1 - B) * (1 - sun * np.float32([.08, .42, .80]) * .8)
save(B, 'fond-pepiniere')

# ---------- Feuilles de la pépinière ----------
o = np.float32([330, 560]); z = lambda P: np.float32(P) / 1.923 + o
L1 = z([(359,412),(350,520),(325,620),(300,690),(279,728),(275,650),(287,560),(318,475)])
L2 = z([(518,312),(540,400),(546,480),(530,574),(510,525),(499,440),(504,360)])
leaf(nurs, L1, 'feuille-grande', 28, 1150, 9, 120, 40)
leaf(nurs, L2, 'feuille-moyenne', -62, 620, 1.5, 46, -30)
leaf(nurs, L1, 'feuille-petite', 100, 420, 4, 80, 55)
