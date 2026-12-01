import subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
SONG = os.environ.get('SONG', '/mnt/user-data/uploads/Falling_Into_You.wav')
OUT = sys.argv[1]
ONLY = [float(a) for a in sys.argv[2:]]          # preview times
START, END = 9.0, 32.0
DROP = 17.25                                       # absolute time of beat drop
BEAT = 0.46875                                     # 128 BPM (measured from hits)
W, H, FPS = 1080, 1920, 30
DUR = END - START
rng = np.random.default_rng(7)

F = '/usr/share/fonts/truetype/'
anton = lambda s: ImageFont.truetype(F + 'google-fonts/ofl/anton/Anton-Regular.ttf', s)
fira = lambda s: ImageFont.truetype(F + 'google-fonts/ofl/firasans/FiraSans-LightItalic.ttf', s)
mono = ImageFont.truetype(F + 'dejavu/DejaVuSansMono-Bold.ttf', 40)

# ---- audio energy per frame ----
sr = 22050
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(START), '-t', str(DUR), '-i', SONG,
                      '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.float32)
spf = sr // FPS
nfr = int(DUR * FPS)
env = np.array([np.sqrt((x[i*spf:(i+1)*spf]**2).mean() + 1e-9) for i in range(nfr)])
env = env / np.percentile(env, 98)
sm = np.copy(env)
for i in range(1, nfr): sm[i] = max(env[i], sm[i-1]*0.88)    # punchy decay

# ---- static layers ----
yy = np.linspace(0, 1, H)[:, None, None]
top = np.array([6, 4, 22]); mid = np.array([38, 10, 58]); bot = np.array([110, 22, 70])
grad = np.where(yy < .6, top + (mid-top)*(yy/.6), mid + (bot-mid)*((yy-.6)/.4))
grad = np.broadcast_to(grad, (H, W, 3)).astype(np.float32)

NS = 900
sx, sy = rng.uniform(0, W, NS), rng.uniform(0, H*0.85, NS)
ssz = rng.choice([1, 1, 1, 2, 2, 3], NS); sph = rng.uniform(0, 6.28, NS); ssp = rng.uniform(.5, 3, NS)

# city skyline silhouette with lit windows
sky = Image.new('L', (W, H), 0); win = Image.new('L', (W, H), 0)
d, dw = ImageDraw.Draw(sky), ImageDraw.Draw(win)
xpos = 0
while xpos < W:
    bw = int(rng.uniform(50, 140)); bh = int(rng.uniform(120, 520))
    d.rectangle([xpos, H-bh, xpos+bw, H], fill=255)
    for wy in range(H-bh+20, H-10, 28):
        for wx in range(xpos+10, xpos+bw-10, 22):
            if rng.random() < .28: dw.rectangle([wx, wy, wx+8, wy+12], fill=255)
    xpos += bw + int(rng.uniform(0, 8))
skyline = np.asarray(sky, np.float32)[..., None] / 255
windows = np.asarray(win.filter(ImageFilter.GaussianBlur(2)), np.float32)[..., None] / 255

scan = (1 - 0.18*((np.arange(H) % 4) < 2)).astype(np.float32)[:, None, None]

# falling stars (spawn times)
meteors = []
t = 0.3
while t < DUR:
    dense = (t + START) >= DROP
    meteors.append(dict(t0=t, x=rng.uniform(.1, 1.1)*W, y=rng.uniform(-.05, .45)*H,
                        L=rng.uniform(180, 420), sp=rng.uniform(1400, 2400), life=rng.uniform(.6, 1.1)))
    t += rng.uniform(.25, .6) if dense else rng.uniform(1.2, 2.2)
ang = np.deg2rad(130); dvx, dvy = np.cos(ang), np.sin(ang)

def text_layer(items):
    """items: (text, font, y, alpha, color, glow)"""
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for txt, fnt, y, a, col, gl in items:
        if a <= 0: continue
        for layer, extra in ((img, 0), (glow, 1)):
            dd = ImageDraw.Draw(layer)
            bb = dd.textbbox((0, 0), txt, font=fnt)
            xx = (W - (bb[2]-bb[0]))//2 - bb[0]
            c = (*col, int(255*a)) if not extra else (*gl, int(255*a))
            dd.text((xx, y), txt, font=fnt, fill=c)
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    return Image.alpha_composite(glow, img)

TYPE = "we're falling, falling forever..."
WORDS = ['INTO', 'YOU', 'INTO', 'YOU', 'FALLING', 'FALLING', 'INTO', 'YOU']
PINK, CYAN, WHITE = (255, 120, 200), (120, 220, 255), (255, 245, 250)

def overlay(T):
    """T absolute song time -> list of text items"""
    it = []
    if T < 16.75:
        n = int(np.clip((T-START-0.6)/0.13, 0, len(TYPE)))
        a = min(1, (16.75-T)/0.4)
        it.append((TYPE[:n] + ('_' if int(T*3) % 2 else ' '), fira(76), 1100, a, WHITE, PINK))
    if DROP <= T < DROP + 8*BEAT*2:
        k = int((T-DROP)/BEAT) % 8
        ph = ((T-DROP) % BEAT)/BEAT
        size = int(300 * (1.12 - 0.12*min(1, ph*4)))
        w = WORDS[k]; size = int(size * (0.7 if len(w) > 4 else 1))
        it.append((w, anton(size), 760 - size//2, 1, WHITE, PINK if k % 2 else CYAN))
    if T >= DROP + 16*BEAT:
        a = min(1, (T-DROP-16*BEAT)/0.4)
        it.append(('FALLING', anton(190), 560, a, WHITE, PINK))
        it.append(('INTO YOU', anton(190), 770, a, WHITE, CYAN))
        if T >= 27.2:
            b = min(1, (T-27.2)/0.5)
            it.append(('we\'re falling, falling forever', fira(52), 1040, b*0.9, WHITE, PINK))
    return it

def frame(i):
    t = i / FPS; T = t + START
    e = sm[i]; dropped = T >= DROP
    silent = 16.85 <= T < DROP
    img = grad * (0.75 + 0.35*e if dropped else 0.6 + 0.2*e)
    # stars
    tw = 0.55 + 0.45*np.sin(sph + t*ssp*2)
    pil = Image.new('L', (W, H), 0); dd = ImageDraw.Draw(pil)
    drift = t * 6
    for k in range(NS):
        yk = (sy[k] + drift*ssp[k]) % (H*0.85)
        r = ssz[k]; v = int(255*tw[k])
        dd.ellipse([sx[k]-r, yk-r, sx[k]+r, yk+r], fill=v)
    # meteors
    for m in meteors:
        a = t - m['t0']
        if 0 <= a < m['life']:
            hx, hy = m['x'] + dvx*m['sp']*a, m['y'] + dvy*m['sp']*a*0.6
            fade = 1 - a/m['life']
            for s in range(6):
                f0, f1 = s/6, (s+1)/6
                dd.line([hx - dvx*m['L']*f0, hy - dvy*m['L']*f0*0.6,
                         hx - dvx*m['L']*f1, hy - dvy*m['L']*f1*0.6],
                        fill=int(255*fade*(1-f0)), width=4 if s == 0 else 3)
    st = np.asarray(pil, np.float32)[..., None]/255
    glow = np.asarray(pil.resize((W//4, H//4)).filter(ImageFilter.GaussianBlur(3)).resize((W, H)), np.float32)[..., None]/255
    img = img + st*np.array([255, 240, 255]) + glow*np.array([255, 140, 220])*1.6
    # moon glow pulsing
    cy, cx = 470, W//2
    yy2, xx2 = np.ogrid[:H, :W]
    dist = np.sqrt((xx2-cx)**2 + (yy2-cy)**2)
    halo = np.exp(-(dist/(260 + 90*e))**2)[..., None]
    img = img + halo*np.array([255, 90, 170])*(0.35 + 0.6*e if dropped else 0.2)
    # skyline
    img = img*(1-skyline) + skyline*np.array([8, 4, 16]) + windows*np.array([255, 190, 120])*(0.5 + 0.5*e)
    # text
    items = overlay(T)
    if items:
        tl = np.asarray(text_layer(items), np.float32)
        a = tl[..., 3:]/255
        img = img*(1-a) + tl[..., :3]*a
    # flash on drop
    if dropped and T < DROP + 0.25:
        img = img + 255*(1-(T-DROP)/0.25)
    if silent:
        img = img*0.05
    # ---- VHS ----
    img = np.clip(img, 0, 255)
    sh = int(4 + 10*e) if dropped else 6
    out = np.empty_like(img)
    out[..., 0] = np.roll(img[..., 0], sh, 1)
    out[..., 1] = img[..., 1]
    out[..., 2] = np.roll(img[..., 2], -sh, 1)
    # tracking band
    by = int((t*260) % (H+200)) - 100
    lo, hi = max(0, by), min(H, by+70)
    if hi > lo:
        out[lo:hi] = np.roll(out[lo:hi], int(rng.integers(-25, 25)), 1)*0.9 + 12
    if not dropped:  # lo-fi intro: washed, desaturated
        g = out.mean(2, keepdims=True); out = out*0.55 + g*0.45
    out = out*scan
    out = out + rng.normal(0, 9, (H//2, W//2, 1)).repeat(2, 0).repeat(2, 1)
    out = np.clip(out, 0, 255).astype(np.uint8)
    # OSD
    o = Image.fromarray(out); od = ImageDraw.Draw(o)
    if not silent:
        od.text((70, 150), 'PLAY ▶' if int(t*2) % 2 or dropped else 'PLAY  ', font=mono, fill=(235, 235, 235))
        mm, ss = divmod(int(T), 60)
        od.text((70, 205), f'SP  0:{mm:02d}:{ss:02d}', font=mono, fill=(235, 235, 235))
    return o

if ONLY:
    for T in ONLY:
        frame(int((T-START)*FPS)).save(f'{OUT}_{T:05.2f}.png')
    sys.exit()

ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                       '-r', str(FPS), '-i', '-', '-ss', str(START), '-t', str(DUR), '-i', SONG,
                       '-map', '0:v', '-map', '1:a',
                       '-af', f'afade=t=in:d=0.3,afade=t=out:st={DUR-0.8}:d=0.8',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                       '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', OUT],
                      stdin=subprocess.PIPE)
for i in range(nfr):
    ff.stdin.write(np.asarray(frame(i)).tobytes())
    if i % 60 == 0: print(i, nfr, flush=True)
ff.stdin.close(); ff.wait()
print('done')
