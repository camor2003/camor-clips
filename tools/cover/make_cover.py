"""Square 3000x3000 single cover from a photo URL. usage: make_cover.py job.json"""
import json, os, sys, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts')
j = json.load(open(sys.argv[1])); N = 3000
req = urllib.request.Request(j['url'], headers={'User-Agent': 'Mozilla/5.0'})
im = Image.open(urllib.request.urlopen(req, timeout=180)).convert('RGB')
w, h = im.size; s = min(w, h); fx, fy = j.get('focus', [0.5, 0.5])
x0 = int(max(0, min(w - s, fx * w - s / 2))); y0 = int(max(0, min(h - s, fy * h - s / 2)))
im = im.crop((x0, y0, x0 + s, y0 + s)).resize((N, N), Image.LANCZOS)
im = ImageEnhance.Contrast(im).enhance(1.12); im = ImageEnhance.Color(im).enhance(1.1)
a = np.asarray(im, np.float32)
tint = np.array(j.get('tint', [255, 120, 190]), np.float32)
a = a * 0.86 + tint * 0.06
yy, xx = np.mgrid[:N, :N]; r = np.sqrt((xx - N/2)**2 + (yy - N/2)**2) / (N * 0.72)
a *= (1 - 0.55 * np.clip(r, 0, 1)**2)[..., None]
grad = np.clip((yy - N*0.55) / (N*0.45), 0, 1)[..., None]
a *= (1 - 0.65 * grad)
a += np.random.default_rng(1).normal(0, 6, (N, N, 1))
im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
d = ImageDraw.Draw(im)
title = ImageFont.truetype(os.path.join(FONTS, 'Anton-Regular.ttf'), j.get('title_size', 330))
art = ImageFont.truetype(os.path.join(FONTS, 'FiraSans-SemiBold.ttf'), 120)
glow = Image.new('RGBA', (N, N), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
lines = j.get('title', 'FALLING\nINTO YOU').split('\n'); y = j.get('title_y', 2050)
for ln in lines:
    g.text((N//2, y), ln, font=title, anchor='mm', fill=(*tint.astype(int), 200)); y += int(title.size*1.02)
glow = glow.filter(ImageFilter.GaussianBlur(40)); im.paste(glow, (0, 0), glow)
y = j.get('title_y', 2050)
for ln in lines:
    d.text((N//2, y), ln, font=title, anchor='mm', fill=(255, 248, 245)); y += int(title.size*1.02)
d.text((N//2, j.get('artist_y', 260)), '  '.join(j.get('artist', 'CAMOR')), font=art, anchor='mm', fill=(255, 245, 240))
os.makedirs('covers', exist_ok=True)
im.save(f"covers/{j['name']}.jpg", quality=95)
im.resize((1080, 1080), Image.LANCZOS).save(f"covers/{j['name']}_preview.jpg", quality=90)
print('cover', j['name'])
