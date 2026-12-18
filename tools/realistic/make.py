"""Build a TikTok clip from real stock footage + the song + lyric overlays.

usage: python make.py jobs/<job>.json   -> writes <name>.mp4 in repo root
job json:
  name, song (path), song_start (s), clips: [{url, start, dur}], lines: [{t0, t1, text, big?}],
  grade (optional ffmpeg eq string)
"""
import json, os, subprocess, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(ROOT, '..', 'fonts')
job = json.load(open(sys.argv[1]))
work = 'work_' + job['name']; os.makedirs(work, exist_ok=True)

def run(cmd):
    print('+', ' '.join(cmd)[:300], flush=True); subprocess.run(cmd, check=True)

# 1. download + cut + crop each clip
segs = []
for i, c in enumerate(job['clips']):
    src = f'{work}/src{i}'
    cache = os.path.join('clipcache', job.get('cache', job['name']), f'src{i}.mp4')
    if not os.path.exists(src) and os.path.exists(cache) and (c.get('fal_scene') or c.get('hf_scene')):
        import shutil; shutil.copy(cache, src); print('cached', cache, flush=True)
    if not os.path.exists(src) and c.get('hf_scene'):
        run(['python', os.path.join(ROOT, '..', 'aichar', 'hf_gen.py'), c['hf_scene'], str(c.get('seed', 2003)), str(c['dur']), src + '.mp4'])
        os.rename(src + '.mp4', src)
    if not os.path.exists(src) and c.get('fal_scene'):
        run(['python', os.path.join(ROOT, '..', 'aichar', 'fal_gen.py'), c['fal_scene'], str(c['dur']), src + '.mp4'])
        os.rename(src + '.mp4', src)
        import shutil; os.makedirs(os.path.dirname(cache), exist_ok=True); shutil.copy(src, cache)
    if not os.path.exists(src) and c.get('ai_prompt'):
        run(['python', os.path.join(ROOT, '..', 'aichar', 'gen.py'), c['ai_prompt'], str(c.get('seed', 7)),
             str(c['dur']), src + '.mp4', c.get('motion', 'in')]); os.rename(src + '.mp4', src)
    if not os.path.exists(src):
        req = urllib.request.Request(c['url'], headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=180) as r, open(src, 'wb') as f: f.write(r.read())
    out = f'{work}/seg{i}.mp4'
    grade = job.get('grade', 'eq=contrast=1.06:saturation=1.12:gamma=0.96')
    vf = (f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},'
          f'{grade},vignette=PI/4.5,noise=alls={job.get("grain", 7)}:allf=t,format=yuv420p')
    run(['ffmpeg', '-y', '-v', 'error', '-ss', str(c.get('start', 0)), '-t', str(c['dur']), '-i', src,
         '-an', '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', out])
    segs.append(out)
XF = float(job.get('xfade', 0))
if XF > 0 and len(segs) > 1:
    ins = []; [ins.extend(['-i', s_]) for s_ in segs]
    fcx = []; prev = '[0:v]'; off = 0.0
    for i in range(1, len(segs)):
        off += job['clips'][i-1]['dur'] - XF
        fcx.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]"); prev = f'[x{i}]'
    run(['ffmpeg', '-y', '-v', 'error', *ins, '-filter_complex', ';'.join(fcx), '-map', prev,
         '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', f'{work}/video.mp4'])
    total = sum(c['dur'] for c in job['clips']) - XF * (len(segs) - 1)
else:
    with open(f'{work}/list.txt', 'w') as f:
        for s_ in segs: f.write(f"file '{os.path.abspath(s_)}'\n")
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{work}/list.txt', '-c', 'copy', f'{work}/video.mp4'])
    total = sum(c['dur'] for c in job['clips'])

# 2. lyric overlays
def text_png(text, path, big=False):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    fs = 150 if big else job.get('lyric_size', 98); lh = 170 if big else int(fs * 1.22)
    font = ImageFont.truetype(os.path.join(FONTS, 'Anton-Regular.ttf' if big else job.get('lyric_font', 'Cardo-Italic.ttf')), fs)
    lines = text.split('\n'); y = (820 if big else job.get('lyric_y', 1060)) - (len(lines)-1)*lh//2
    for ln in lines:
        for layer, col in ((sh, (0, 0, 0, 200)), (im, (255, 250, 242, 255))):
            ImageDraw.Draw(layer).text((W//2, y), ln, font=font, fill=col, anchor='mm')
        y += lh
    out = Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), im); out.save(path)

def hook_png(text, path):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    font = ImageFont.truetype(os.path.join(FONTS, 'FiraSans-SemiBold.ttf'), job.get('hook_size', 60))
    lines = text.split('\n'); hs = job.get('hook_size', 60); y = 330 - (len(lines)-1)*int(hs*0.63)
    for ln in lines:
        d.text((W//2, y), ln, font=font, fill=(255, 255, 255, 255), anchor='mm', stroke_width=7, stroke_fill=(0, 0, 0, 255))
        y += int(hs*1.27)
    im.save(path)

inputs = ['-i', f'{work}/video.mp4']
fc = []; last = '[0:v]'
lines_all = list(job.get('lines', []))
if job.get('auto_lyrics'):
    import re
    al = json.load(open(os.path.join(ROOT, '..', 'falling-into-you', 'lines.json')))['lines']
    ss = job['song_start']; lines_all = []
    al = [l for l in al if not re.search('[а-яА-Я]', l['text'])]
    for i, l in enumerate(al):
        a, b = l['start'] - ss, l['end'] - ss
        nxt = al[i+1]['start'] - ss if i+1 < len(al) else b + 0.5
        b = min(max(b + 0.3, b), nxt)
        if b <= 0.1 or a >= total - 0.3: continue
        t = l['text'].strip().rstrip(',')
        if len(t) > 22 and ', ' in t: t = t.replace(', ', ',\n', 1)
        elif len(t) > 22:
            w = t.split(); h = len(w)//2; t = ' '.join(w[:h]) + '\n' + ' '.join(w[h:])
        lines_all.append({'t0': round(max(0, a - 0.05), 2), 't1': round(min(total, b), 2), 'text': t.lower()})
if job.get('hook'):
    lines_all.insert(0, {'t0': 0, 't1': None, 'text': job['hook'], 'hook': True})
for k, ln in enumerate(lines_all):
    if ln.get('hook'):
        p = f'{work}/hook.png'; hook_png(ln['text'], p)
        inputs += ['-loop', '1', '-t', str(total), '-i', p]
        fc.append(f"[{k+1}:v]format=rgba,setpts=PTS-STARTPTS[o{k}]")
        fc.append(f"{last}[o{k}]overlay=0:0:eof_action=pass[v{k}]"); last = f'[v{k}]'
        continue
    p = f'{work}/t{k}.png'; text_png(ln['text'], p, ln.get('big', False))
    d = ln['t1'] - ln['t0']
    inputs += ['-loop', '1', '-t', str(d), '-i', p]
    fc.append(f"[{k+1}:v]format=rgba,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st={max(0, d-0.25)}:d=0.25:alpha=1,"
              f"setpts=PTS-STARTPTS+{ln['t0']}/TB[o{k}]")
    fc.append(f"{last}[o{k}]overlay=0:0:eof_action=pass[v{k}]"); last = f'[v{k}]'
n = len(lines_all) + 1
inputs += ['-ss', str(job['song_start']), '-t', str(total), '-i', job['song']]
fc.append(f"[{n}:a]afade=t=in:d=0.15,afade=t=out:st={total-0.6}:d=0.6[a]")
run(['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', ';'.join(fc), '-map', ('0:v' if last == '[0:v]' else last), '-map', '[a]',
     '-t', str(total), '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M',
     '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', f"{job['name']}.mp4"])
print('done', job['name'])
