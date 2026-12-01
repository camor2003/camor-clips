"""Video 2: 'Falling through the stars' — warp tunnel, constellation heart, final chorus."""
import subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
SONG = os.environ.get('SONG', '/mnt/user-data/uploads/Falling_Into_You.wav')
OUT = sys.argv[1]
ONLY = [float(a) for a in sys.argv[2:]]
START, END = 195.5, 221.9
DROP = 199.98
BEAT = 0.46875
BAR2 = 8 * BEAT                       # one lyric line ~ 2 bars
W, H, FPS = 1080, 1920, 30
DUR = END - START
rng = np.random.default_rng(11)

F = '/usr/share/fonts/truetype/'
anton = lambda s: ImageFont.truetype(F + 'google-fonts/ofl/anton/Anton-Regular.ttf', s)
fira = lambda s: ImageFont.truetype(F + 'google-fonts/ofl/firasans/FiraSans-LightItalic.ttf', s)
mono = ImageFont.truetype(F + 'dejavu/DejaVuSansMono-Bold.ttf', 40)

# ---- audio envelope ----
sr = 22050
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(START), '-t', str(DUR), '-i', SONG,
                      '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.float32)
spf = sr // FPS; nfr = int(DUR * FPS)
env = np.array([np.sqrt((x[i*spf:(i+1)*spf]**2).mean() + 1e-9) for i in range(nfr)])
env /= np.percentile(env, 98)
sm = env.copy()
for i in range(1, nfr): sm[i] = max(env[i], sm[i-1]*0.85)

# ---- background: deep blue → violet ----
yy = np.linspace(0, 1, H)[:, None, None]
top = np.array([2, 6, 24]); bot = np.array([40, 12, 70])
grad = np.broadcast_to(top + (bot-top)*yy**1.5, (H, W, 3)).astype(np.float32)
YY, XX = np.ogrid[:H, :W]
CX, CY = W//2, int(H*0.42)
rad = np.sqrt((XX-CX)**2 + (YY-CY)**2).astype(np.float32)
scan = (1 - 0.18*((np.arange(H) % 4) < 2)).astype(np.float32)[:, None, None]

# ---- warp stars (3D) ----
N = 700
px = rng.uniform(-1, 1, N); py = rng.uniform(-1, 1, N); pz = rng.uniform(0.05, 1, N)
pcol = rng.choice([0, 1, 2], N, p=[.5, .3, .2])
COLS = [(255, 255, 255), (130, 220, 255), (255, 130, 210)]
FOC = 520

# ---- heart constellation ----
NH = 22
ts = np.linspace(0, 2*np.pi, NH, endpoint=False) + np.pi
hx = 16*np.sin(ts)**3
hy = -(13*np.cos(ts) - 5*np.cos(2*ts) - 2*np.cos(3*ts) - np.cos(4*ts))
hx = CX + hx*21; hy = CY + hy*21 - 20
hx += rng.normal(0, 6, NH); hy += rng.normal(0, 6, NH)
HEART_START = DROP + 2*BAR2            # heart draws during line 3 ("heaven is wherever you are")
HEART_FULL = HEART_START + BAR2
SHATTER = DROP + 4*BAR2 + 0.0          # heart bursts into falling stars on last line
shard_v = np.stack([rng.uniform(-300, 300, NH), rng.uniform(200, 900, NH)], 1)

LINES = ["we're falling, falling forever",
         "lost in the lights together",
         "heaven is wherever you are",
         "you're my favorite falling star",
         "we're falling, falling forever"]
BIG = ['FALLING', 'TOGETHER', 'HEAVEN', 'FALLING STAR', 'FOREVER']
PINK, CYAN, WHITE = (255, 120, 200), (110, 215, 255), (255, 248, 252)

def text_layer(items):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for txt, fnt, y, a, col, gl in items:
        if a <= 0: continue
        for layer, g in ((img, 0), (glow, 1)):
            dd = ImageDraw.Draw(layer); bb = dd.textbbox((0, 0), txt, font=fnt)
            xx = (W-(bb[2]-bb[0]))//2 - bb[0]
            dd.text((xx, y), txt, font=fnt, fill=(*(gl if g else col), int(255*a)))
    return Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(24)), img)

def overlay(T):
    it = []
    if T < DROP - 0.35:
        a = min(1, (T-START)/0.6, (DROP-0.35-T)/0.3)
        it.append(("not even when", fira(70), 1180, a, WHITE, CYAN))
        it.append(("the stars burn out...", fira(70), 1270, a, WHITE, CYAN))
    elif T >= DROP:
        k = int((T-DROP)//BAR2)
        if k < len(LINES):
            lt = (T-DROP) - k*BAR2
            a = min(1, lt/0.25, (BAR2-lt)/0.2)
            ph = ((T-DROP) % BEAT)/BEAT
            sz = int((230 if len(BIG[k]) < 9 else 165) * (1.08 - 0.08*min(1, ph*4)))
            it.append((BIG[k], anton(sz), 1250, a, WHITE, PINK if k % 2 == 0 else CYAN))
            it.append((LINES[k], fira(58), 1250 + int(sz*1.3) + 25, a*0.95, WHITE, PINK))
        else:
            a = min(1, (T-DROP-5*BAR2)/0.4)
            it.append(('FALLING', anton(200), 1130, a, WHITE, PINK))
            it.append(('INTO YOU', anton(200), 1350, a, WHITE, CYAN))
    return it

def frame(i):
    global pz, px, py
    t = i/FPS; T = t + START; e = sm[i]
    dropped = T >= DROP; silent = DROP-0.35 <= T < DROP
    img = grad * (1.0 + 0.5*e if dropped else 0.8)
    # ---- warp ----
    speed = (0.25 + 1.1*e) if dropped else 0.04
    oz = pz.copy(); pz -= speed/FPS
    dead = pz <= 0.02
    px[dead] = rng.uniform(-1, 1, dead.sum()); py[dead] = rng.uniform(-1, 1, dead.sum()); pz[dead] = 1; oz[dead] = 1
    pil = Image.new('RGB', (W, H)); dd = ImageDraw.Draw(pil)
    sx0, sy0 = CX + px*FOC/oz, CY + py*FOC/oz
    sx1, sy1 = CX + px*FOC/pz, CY + py*FOC/pz
    br = np.clip(1.2 - pz, 0.15, 1)
    for k in range(N):
        c = tuple(int(v*br[k]) for v in COLS[pcol[k]])
        wdt = 1 + int(3*(1-pz[k]))
        if dropped: dd.line([sx0[k], sy0[k], sx1[k], sy1[k]], fill=c, width=wdt)
        else: dd.ellipse([sx1[k]-wdt/2, sy1[k]-wdt/2, sx1[k]+wdt/2, sy1[k]+wdt/2], fill=c)
    # ---- heart ----
    if HEART_START <= T:
        if T < SHATTER:
            prog = np.clip((T-HEART_START)/(HEART_FULL-HEART_START), 0, 1)*NH
            pulse = 1 + 0.06*e
            hxx = CX + (hx-CX)*pulse; hyy = CY + (hy-CY)*pulse
            nseg = int(prog)
            for k in range(nseg):
                dd.line([hxx[k], hyy[k], hxx[(k+1) % NH], hyy[(k+1) % NH]], fill=(255, 150, 215), width=4)
            for k in range(min(NH, nseg+1)):
                r = 9 + 6*e
                dd.ellipse([hxx[k]-r, hyy[k]-r, hxx[k]+r, hyy[k]+r], fill=(255, 255, 255))
        else:
            a = T - SHATTER
            fade = max(0, 1 - a/2.5)
            for k in range(NH):
                x0 = hx[k] + shard_v[k, 0]*a; y0 = hy[k] + shard_v[k, 1]*a + 300*a*a
                dd.line([x0, y0, x0 - shard_v[k, 0]*0.25, y0 - (shard_v[k, 1]+600*a)*0.25],
                        fill=tuple(int(v*fade) for v in (255, 170, 225)), width=5)
                dd.ellipse([x0-8, y0-8, x0+8, y0+8], fill=tuple(int(255*fade) for _ in range(3)))
    st = np.asarray(pil, np.float32)
    glow = np.asarray(pil.resize((W//4, H//4)).filter(ImageFilter.GaussianBlur(4)).resize((W, H)), np.float32)
    img = img + st + glow*2.2
    # center core glow (the light we fall into)
    core = np.exp(-(rad/(140 + 260*e if dropped else 90 + 30*np.sin(t*3)))**2)[..., None]
    img = img + core*np.array([140, 200, 255])*(0.9 if dropped else 0.6)
    # text
    items = overlay(T)
    if items:
        tl = np.asarray(text_layer(items), np.float32); a = tl[..., 3:]/255
        img = img*(1-a) + tl[..., :3]*a
    if dropped and T < DROP + 0.3: img = img + 255*(1-(T-DROP)/0.3)
    if silent: img = img*0.03
    # ---- VHS ----
    img = np.clip(img, 0, 255)
    sh = int(4 + 12*e) if dropped else 5
    out = np.empty_like(img)
    out[..., 0] = np.roll(img[..., 0], sh, 1); out[..., 1] = img[..., 1]; out[..., 2] = np.roll(img[..., 2], -sh, 1)
    by = int((t*300) % (H+200)) - 100; lo, hi = max(0, by), min(H, by+60)
    if hi > lo: out[lo:hi] = np.roll(out[lo:hi], int(rng.integers(-25, 25)), 1)*0.9 + 12
    if not dropped:
        g = out.mean(2, keepdims=True); out = out*0.5 + g*0.5
    out = out*scan + rng.normal(0, 9, (H//2, W//2, 1)).repeat(2, 0).repeat(2, 1)
    o = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); od = ImageDraw.Draw(o)
    if not silent:
        if int(t*2) % 2: od.ellipse([70, 158, 100, 188], fill=(235, 40, 40))
        od.text((115, 150), 'REC', font=mono, fill=(235, 235, 235))
        od.text((70, 210), 'DEC. 01 1999', font=mono, fill=(235, 235, 235))
        od.text((70, 260), f'AM 12:{int(T)//60:02d}:{int(T)%60:02d}', font=mono, fill=(235, 235, 235))
    return o

if ONLY:
    # simulate star motion up to each requested time
    targets = sorted(int((T-START)*FPS) for T in ONLY)
    for i in range(targets[-1]+1):
        f = frame(i) if i in targets else None
        if f: f.save(f'{OUT}_{(i/FPS+START):06.2f}.png')
        elif not f:
            # cheap advance of warp state
            e = sm[i]; T = i/FPS+START
            pz -= ((0.25+1.1*e) if T >= DROP else 0.04)/FPS
            dead = pz <= 0.02; pz[dead] = 1
    sys.exit()

ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                       '-r', str(FPS), '-i', '-', '-ss', str(START), '-t', str(DUR), '-i', SONG,
                       '-map', '0:v', '-map', '1:a',
                       '-af', f'afade=t=in:d=0.4,afade=t=out:st={DUR-1.0}:d=1.0',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-maxrate', '14M', '-bufsize', '28M',
                       '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', OUT],
                      stdin=subprocess.PIPE)
for i in range(nfr):
    ff.stdin.write(np.asarray(frame(i)).tobytes())
    if i % 60 == 0: print(i, nfr, flush=True)
ff.stdin.close(); ff.wait(); print('done')
