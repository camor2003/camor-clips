"""Video 5: cassette tape release countdown. usage: render5.py OUT START END TAGLINE [preview_times...]"""
import sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

OUT = sys.argv[1]; START, END = float(sys.argv[2]), float(sys.argv[3]); TAG = sys.argv[4]
ONLY = [float(a) for a in sys.argv[5:]]
DUR = END-START; nfr = int(DUR*FPS)
sm = envelope(START, DUR)
YY, XX = np.ogrid[:H, :W]
CX, CY = W//2, 900
rad = np.sqrt((XX-CX)**2 + (YY-CY)**2).astype(np.float32)
yy = np.linspace(0, 1, H)[:, None, None]
bg = np.broadcast_to(np.array([12, 4, 28]) + np.array([70, 10, 60])*yy, (H, W, 3)).astype(np.float32)
NS = 160
dx, dy, dsz = rng.uniform(0, W, NS), rng.uniform(0, H, NS), rng.uniform(1, 4, NS)

def cassette(ang, e):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    bw, bh = 820, 520; x0, y0 = CX-bw//2, CY-bh//2
    d.rounded_rectangle([x0, y0, x0+bw, y0+bh], 36, fill=(28, 22, 40, 255), outline=(255, 120, 200, 255), width=6)
    d.rounded_rectangle([x0+50, y0+40, x0+bw-50, y0+300], 18, fill=(245, 235, 240, 255))
    d.rectangle([x0+50, y0+40, x0+bw-50, y0+100], fill=(255, 110, 190, 255))
    d.rectangle([x0+50, y0+100, x0+bw-50, y0+118], fill=(110, 215, 255, 255))
    lab = anton(58); t = 'FALLING INTO YOU'; bb = d.textbbox((0, 0), t, font=lab)
    d.text((CX-(bb[2]-bb[0])//2-bb[0], y0+128), t, font=lab, fill=(30, 20, 50, 255))
    d.rounded_rectangle([CX-250, y0+170+60, CX+250, y0+290], 50, fill=(20, 14, 30, 255))
    for rx in (CX-150, CX+150):
        r = 52
        d.ellipse([rx-r, y0+260-r, rx+r, y0+260+r], fill=(240, 235, 245, 255))
        for k in range(6):
            a = ang + k*math.pi/3
            d.line([rx, y0+260, rx+40*math.cos(a), y0+260+40*math.sin(a)], fill=(30, 20, 50, 255), width=9)
        d.ellipse([rx-14, y0+246, rx+14, y0+274], fill=(30, 20, 50, 255))
    d.polygon([(x0+160, y0+bh), (x0+210, y0+380), (x0+bw-210, y0+380), (x0+bw-160, y0+bh)], fill=(40, 32, 56, 255))
    return im

state = {'ang': 0.0}
def frame(i):
    t = i/FPS; T = t+START; e = sm[i]
    state['ang'] += (4 + 10*e)/FPS
    img = bg*(0.8 + 0.5*e)
    img = img + np.exp(-(rad/(380 + 220*e))**2)[..., None]*np.array([255, 80, 180])*(0.35 + 0.55*e)
    pil = Image.new('RGB', (W, H)); dd = ImageDraw.Draw(pil)
    for k in range(NS):
        y = (dy[k] - t*90*dsz[k]) % H
        dd.ellipse([dx[k]-dsz[k], y-dsz[k], dx[k]+dsz[k], y+dsz[k]], fill=(255, 220, 245))
    img = img + np.asarray(pil, np.float32)*0.8
    s = 1 + 0.05*e
    cas = cassette(state['ang'], e)
    if s != 1:
        cw, ch = int(W*s), int(H*s)
        cas = cas.resize((cw, ch)).crop(((cw-W)//2, (ch-H)//2, (cw-W)//2+W, (ch-H)//2+H))
    ca = np.asarray(cas, np.float32); a = ca[..., 3:]/255
    img = img*(1-a) + ca[..., :3]*a
    ph = ((T-START) % BEAT)/BEAT
    sz = int(200*(1.1 - 0.1*min(1, ph*4)))
    items = [('FALLING INTO YOU', anton(120), 330, 1, WHITE, PINK),
             (TAG, anton(sz), 1260, 1, WHITE, CYAN),
             ('late night love song', fira(56), 1260 + int(sz*1.3) + 20, 0.9, WHITE, PINK)]
    img = comp_text(img, items)
    if t < 0.2: img = img + 200*(1 - t/0.2)
    o = vhs(img, t, e)
    od = ImageDraw.Draw(o)
    od.text((70, 150), 'PLAY ▶', font=mono, fill=(235, 235, 235))
    return o

if ONLY:
    for T in ONLY: frame(int((T-START)*FPS)).save(f'{OUT}_{T:06.2f}.png')
    sys.exit()
encode(frame, nfr, START, DUR, OUT, fade_out=0.4)
print('done')
