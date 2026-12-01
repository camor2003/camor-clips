"""Video 4: jersey club post-chorus — beat-cut strobe, chopped words. Short & loopable."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

OUT = sys.argv[1]; ONLY = [float(a) for a in sys.argv[2:]]
START, END, DROP = 224.3, 233.45, 226.0
DUR = END-START; nfr = int(DUR*FPS)
sm = envelope(START, DUR, decay=0.8)
YY, XX = np.ogrid[:H, :W]
CX, CY = W//2, 860
ang = np.arctan2(YY-CY, XX-CX).astype(np.float32)
rad = np.sqrt((XX-CX)**2 + (YY-CY)**2).astype(np.float32)
BGS = [np.array(c, np.float32) for c in [(150, 20, 110), (10, 60, 120), (60, 10, 90), (5, 5, 20)]]
WORDS = ['INTO-', 'INTO-', 'INTO', 'YOU', 'FALL-', 'FALL-', 'FALLING', 'THROUGH']
NS = 300
sx, sy = rng.uniform(0, W, NS), rng.uniform(0, H, NS)

def frame(i):
    t = i/FPS; T = t+START; e = sm[i]
    if T < DROP:
        rise = (T-START)/(DROP-START)
        img = np.zeros((H, W, 3), np.float32) + np.array([8, 4, 22])
        core = np.exp(-(rad/(80 + 500*rise**2))**2)[..., None]
        img = img + core*np.array([255, 200, 245])*(0.3 + 0.9*rise)
        a = 0.5 + 0.5*(int(T*12) % 2)
        items = [('into you', fira(80), 1250, a*(0.4 + 0.6*rise), WHITE, PINK)]
        img = comp_text(img, items)
        o = vhs(img, t, e, desat=True, shift=4 + int(10*rise))
    else:
        b = int((T-DROP)/BEAT); ph = ((T-DROP) % BEAT)/BEAT
        bgc = BGS[b % 4]
        img = np.zeros((H, W, 3), np.float32) + bgc*(0.7 + 0.6*e)
        rays = (np.sin(ang*12 + (T-DROP)*2.5 + b*0.7) > 0.55).astype(np.float32)[..., None]
        img = img + rays*np.exp(-rad/900)[..., None]*np.array([255, 255, 255])*0.18*(0.5 + e)
        pil = Image.new('RGB', (W, H)); dd = ImageDraw.Draw(pil)
        burst = ph*1.2
        for k in range(NS):
            dx, dy = sx[k]-CX, sy[k]-CY
            x2, y2 = CX + dx*(1+burst), CY + dy*(1+burst)
            dd.line([CX + dx*(1+burst*0.7), CY + dy*(1+burst*0.7), x2, y2], fill=(255, 255, 255), width=2)
        st = np.asarray(pil, np.float32)
        img = img + st*(1-ph)*0.8
        w = WORDS[b % 8]
        sz = int((330 if len(w) <= 5 else 230)*(1.18 - 0.18*min(1, ph*3)))
        items = [(w, anton(sz), CY - sz//2 - 40, 1, WHITE, CYAN if b % 2 else PINK)]
        if b % 8 >= 6 or w == 'YOU':
            items.append(('falling into you', fira(64), CY + int(sz*0.75), 0.9, WHITE, PINK))
        img = comp_text(img, items)
        if ph < 0.12: img = img + 120*(1-ph/0.12)
        o = vhs(img, t, e, shift=int(6 + 18*(1-ph)))
    od = ImageDraw.Draw(o)
    od.text((70, 150), 'PLAY ▶▶', font=mono, fill=(235, 235, 235))
    return o

if ONLY:
    for T in ONLY: frame(int((T-START)*FPS)).save(f'{OUT}_{T:06.2f}.png')
    sys.exit()
encode(frame, nfr, START, DUR, OUT, fade_out=0.35)
print('done')
