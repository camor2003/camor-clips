"""Video 3: 'Night drive' — synthwave road, moon, chorus 2."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from common import *

OUT = sys.argv[1]; ONLY = [float(a) for a in sys.argv[2:]]
START, END, DROP = 130.5, 158.6, 133.3
DUR = END - START; nfr = int(DUR*FPS)
sm = envelope(START, DUR)
BAR2 = 8*BEAT
HZ = 1060; VX = W//2

yy = np.linspace(0, 1, H)[:, None, None]
sky_top, sky_hz = np.array([4, 4, 26]), np.array([120, 30, 110])
ground = np.array([10, 4, 24])
bg = np.where(yy*H < HZ, sky_top + (sky_hz-sky_top)*((yy*H/HZ)**2.2)[..., :], ground).astype(np.float32)
bg = np.broadcast_to(bg, (H, W, 3)).copy()

# stars
NS = 380
sx, sy = rng.uniform(0, W, NS), rng.uniform(0, HZ-200, NS); sph = rng.uniform(0, 6.3, NS)
# skyline mask on horizon
sk = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sk); xp = 0
while xp < W:
    bw = int(rng.uniform(30, 90)); bh = int(rng.uniform(30, 160))
    d.rectangle([xp, HZ-bh, xp+bw, HZ], fill=255); xp += bw
skyline = np.asarray(sk, np.float32)[..., None]/255
# moon (retro striped)
YY, XX = np.ogrid[:H, :W]
MCY, MR = 760, 230
md = np.sqrt((XX-VX)**2 + (YY-MCY)**2)
stripes = np.ones((H, 1))
for k in range(6):
    y0 = MCY + 40 + k*34; stripes[y0:y0+4+k*3] = 0
moon_mask = ((md < MR) * stripes)[..., None].astype(np.float32)
moon_col = (np.array([255, 235, 245])*(1-((YY-MCY+MR)/(2*MR)).clip(0, 1))[..., None] +
            np.array([255, 110, 190])*((YY-MCY+MR)/(2*MR)).clip(0, 1)[..., None]).astype(np.float32)
moon_glow_d = md.astype(np.float32)
band = (1 - 0.6*np.exp(-((np.arange(H)-1420)/230.0)**2)).astype(np.float32)[:, None, None]

LINES = ["we're falling, falling forever", "lost in the lights together", "heaven is wherever you are",
         "you're my favorite falling star", "we're falling, falling forever", "nothing could feel this better",
         "even if we break in two"]
BIG = ['FALLING', 'LOST', 'HEAVEN', 'FALLING STAR', 'FOREVER', 'NOTHING', 'INTO YOU']
meteors = [(rng.uniform(DROP, END), rng.uniform(100, W), rng.uniform(80, 600)) for _ in range(14)]
state = {'z': 0.0}

def overlay(T):
    it = []
    if T < DROP - 0.15:
        a = min(1, (T-START)/0.4, (DROP-0.15-T)/0.2)
        it.append(("if this is a dream,", fira(72), 1240, a, WHITE, PINK))
        it.append(("don't wake me up", fira(72), 1330, a, WHITE, PINK))
    elif T >= DROP:
        k = int((T-DROP)//BAR2)
        if k < len(LINES):
            lt = (T-DROP) - k*BAR2; a = min(1, lt/0.25, (BAR2-lt)/0.2)
            ph = ((T-DROP) % BEAT)/BEAT
            sz = int((230 if len(BIG[k]) < 9 else 170)*(1.08 - 0.08*min(1, ph*4)))
            it.append((BIG[k], anton(sz), 1200, a, WHITE, CYAN if k % 2 else PINK))
            it.append((LINES[k], fira(58), 1200 + int(sz*1.3) + 25, a*0.95, WHITE, CYAN))
    return it

def frame(i):
    t = i/FPS; T = t+START; e = sm[i]; dropped = T >= DROP
    img = bg*(0.9 + 0.4*e if dropped else 0.75)
    state['z'] += ((0.9 + 2.2*e) if dropped else 0.35)/FPS
    z = state['z']
    pil = Image.new('RGB', (W, H)); dd = ImageDraw.Draw(pil)
    tw = 0.5 + 0.5*np.sin(sph + t*4)
    for k in range(NS):
        v = int(220*tw[k]); dd.point((sx[k], sy[k]), fill=(v, v, v))
        if k % 5 == 0: dd.ellipse([sx[k]-1.5, sy[k]-1.5, sx[k]+1.5, sy[k]+1.5], fill=(v, v, v))
    for (t0, mx, my) in meteors:
        a = T - t0
        if 0 <= a < 0.7:
            hx, hy = mx - 1500*a, my + 900*a; f = 1 - a/0.7
            dd.line([hx, hy, hx+260, hy-156], fill=(int(255*f), int(200*f), int(240*f)), width=3)
    # road grid
    gcol = (255, 60, 190) if not dropped else (255, int(60+120*e), 200)
    for k in range(-14, 15):
        dd.line([VX + k*18, HZ, VX + k*260, H], fill=gcol, width=3)
    for n in range(40):
        zz = (n - (z % 1))
        if zz <= 0.05: continue
        y = HZ + 520/zz
        if y > H: continue
        dd.line([0, y, W, y], fill=gcol, width=max(1, int(6/zz)))
    # road side lamps rushing past
    for n in range(12):
        zz = (n + 1 - (z*2 % 1))*0.9
        y = HZ + 520/zz; off = 260 + 2200/zz
        r = max(2, int(26/zz))
        for sgn, c in ((-1, (110, 215, 255)), (1, (255, 200, 120))):
            xx = VX + sgn*off*0.45
            dd.ellipse([xx-r, y-r-8*r, xx+r, y+r-8*r], fill=c)
    st = np.asarray(pil, np.float32)
    glow = np.asarray(pil.resize((W//4, H//4)).filter(ImageFilter.GaussianBlur(4)).resize((W, H)), np.float32)
    img = img + st + glow*1.8
    # moon
    mg = np.exp(-((moon_glow_d-MR).clip(0)/(90 + 140*e if dropped else 70))**2)[..., None]
    img = img + mg*np.array([255, 90, 180])*(0.55 + 0.5*e if dropped else 0.35)
    img = img*(1-moon_mask) + moon_col*moon_mask*(1.0 if dropped else 0.7)
    # skyline over moon bottom / horizon
    img = img*(1-skyline) + skyline*np.array([6, 3, 14])
    img = img*band
    img = comp_text(img, overlay(T))
    if dropped and T < DROP+0.3: img = img + 255*(1-(T-DROP)/0.3)
    o = vhs(img, t, e, desat=not dropped)
    od = ImageDraw.Draw(o)
    od.text((70, 150), 'PLAY ▶', font=mono, fill=(235, 235, 235))
    od.text((70, 205), 'CH 05   SP', font=mono, fill=(235, 235, 235))
    return o

if ONLY:
    tg = sorted(int((T-START)*FPS) for T in ONLY)
    for i in range(tg[-1]+1):
        if i in tg: frame(i).save(f'{OUT}_{i/FPS+START:06.2f}.png')
        else:
            e = sm[i]; state['z'] += ((0.9+2.2*e) if i/FPS+START >= DROP else 0.35)/FPS
    sys.exit()
encode(frame, nfr, START, DUR, OUT)
print('done')
