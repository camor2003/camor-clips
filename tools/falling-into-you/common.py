import subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import os
SONG = os.environ.get('SONG', '/mnt/user-data/uploads/Falling_Into_You.wav')
W, H, FPS = 1080, 1920, 30
BEAT = 0.46875
F = '/usr/share/fonts/truetype/'
anton = lambda s: ImageFont.truetype(F + 'google-fonts/ofl/anton/Anton-Regular.ttf', s)
fira = lambda s: ImageFont.truetype(F + 'google-fonts/ofl/firasans/FiraSans-LightItalic.ttf', s)
mono = ImageFont.truetype(F + 'dejavu/DejaVuSansMono-Bold.ttf', 40)
PINK, CYAN, WHITE = (255, 120, 200), (110, 215, 255), (255, 248, 252)
scan = (1 - 0.18*((np.arange(H) % 4) < 2)).astype(np.float32)[:, None, None]
rng = np.random.default_rng(3)

def envelope(start, dur, decay=0.85):
    sr = 22050
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(dur), '-i', SONG,
                          '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32); spf = sr // FPS; n = int(dur*FPS)
    env = np.array([np.sqrt((x[i*spf:(i+1)*spf]**2).mean() + 1e-9) for i in range(n)])
    env /= np.percentile(env, 98)
    sm = env.copy()
    for i in range(1, n): sm[i] = max(env[i], sm[i-1]*decay)
    return sm

def text_layer(items):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for txt, fnt, y, a, col, gl in items:
        if a <= 0: continue
        for layer, g in ((img, 0), (glow, 1)):
            dd = ImageDraw.Draw(layer); bb = dd.textbbox((0, 0), txt, font=fnt)
            xx = (W-(bb[2]-bb[0]))//2 - bb[0]
            dd.text((xx, y), txt, font=fnt, fill=(*(gl if g else col), int(255*a)))
    return Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(24)), img)

def comp_text(img, items):
    if not items: return img
    tl = np.asarray(text_layer(items), np.float32); a = tl[..., 3:]/255
    return img*(1-a) + tl[..., :3]*a

def vhs(img, t, e, desat=False, shift=None):
    img = np.clip(img, 0, 255)
    sh = shift if shift is not None else int(4 + 12*e)
    out = np.empty_like(img)
    out[..., 0] = np.roll(img[..., 0], sh, 1); out[..., 1] = img[..., 1]; out[..., 2] = np.roll(img[..., 2], -sh, 1)
    by = int((t*300) % (H+200)) - 100; lo, hi = max(0, by), min(H, by+60)
    if hi > lo: out[lo:hi] = np.roll(out[lo:hi], int(rng.integers(-25, 25)), 1)*0.9 + 12
    if desat:
        g = out.mean(2, keepdims=True); out = out*0.5 + g*0.5
    out = out*scan + rng.normal(0, 9, (H//2, W//2, 1)).repeat(2, 0).repeat(2, 1)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

def encode(frame_fn, nfr, start, dur, out, fade_out=1.0):
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-ss', str(start), '-t', str(dur), '-i', SONG,
                           '-map', '0:v', '-map', '1:a',
                           '-af', f'afade=t=in:d=0.3,afade=t=out:st={dur-fade_out}:d={fade_out}',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-maxrate', '14M', '-bufsize', '28M',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', out],
                          stdin=subprocess.PIPE)
    for i in range(nfr):
        ff.stdin.write(np.asarray(frame_fn(i)).tobytes())
    ff.stdin.close(); ff.wait()
