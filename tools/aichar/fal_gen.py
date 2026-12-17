"""Masked CAMOR character -> real AI video clip via fal.ai (needs env FAL_KEY).
usage: python fal_gen.py "<scene/action prompt>" <dur> <out.mp4>
1) master character image (created once, saved to tools/aichar/master.jpg, reused as reference)
2) scene still with the same character (image edit with reference)
3) image-to-video (6 s), stretched/cut to <dur>
"""
import sys, os, json, time, urllib.request, subprocess
KEY = os.environ.get('FAL_KEY', '').strip()
if not KEY: sys.exit('FAL_KEY missing')
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, 'master.jpg')
MASTER_URL = 'https://raw.githubusercontent.com/camor2003/camor-clips/falling-into-you/tools/aichar/master.jpg'
CHAR = open(os.path.join(HERE, 'character.txt')).read().strip()

def call(endpoint, payload, timeout=900):
    h = {'Authorization': 'Key ' + KEY, 'Content-Type': 'application/json'}
    req = urllib.request.Request('https://queue.fal.run/' + endpoint, json.dumps(payload).encode(), h)
    sub = json.load(urllib.request.urlopen(req, timeout=60))
    t0 = time.time()
    while time.time() - t0 < timeout:
        time.sleep(5)
        st = json.load(urllib.request.urlopen(urllib.request.Request(sub['status_url'], headers=h), timeout=60))
        if st.get('status') == 'COMPLETED': break
        if st.get('status') in ('FAILED', 'ERROR'): raise RuntimeError(str(st)[:500])
    return json.load(urllib.request.urlopen(urllib.request.Request(sub['response_url'], headers=h), timeout=60))

def first(options):
    last = None
    for ep, payload, pick in options:
        try:
            print('fal:', ep, flush=True)
            return pick(call(ep, payload))
        except Exception as e:
            body = ''
            try: body = e.read().decode()[:400]
            except Exception: pass
            last = e; print('  failed:', str(e)[:200], body, flush=True)
    raise SystemExit(f'all endpoints failed: {last}')

def get(url, path):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=300) as r:
        open(path, 'wb').write(r.read())

scene, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
RAW = scene.startswith('RAW:')
if RAW: scene = scene[4:].strip()
img_pick = lambda r: r['images'][0]['url']
if not os.path.exists(MASTER):
    url = first([
        ('fal-ai/flux/dev', {'prompt': CHAR + ', standing in a dark studio, centered portrait, plain dark background, realistic photo',
                             'image_size': 'portrait_16_9', 'num_images': 1}, img_pick),
        ('fal-ai/flux/schnell', {'prompt': CHAR + ', centered portrait, dark background, realistic photo',
                                 'image_size': 'portrait_16_9'}, img_pick)])
    get(url, MASTER); ref = url
else:
    ref = MASTER_URL
still = first([('fal-ai/flux/dev', {'prompt': 'photorealistic cinematic film still, ' + scene + ', vertical, no text',
                                     'image_size': 'portrait_16_9', 'num_images': 1}, img_pick)]) if RAW else first([
    ('fal-ai/nano-banana/edit', {'prompt': 'Keep exactly the same young man from the reference image: same face, short dark curly hair with skin fade, '
                                 'black cloth face mask over nose and mouth, black headphones around neck, silver chain, black bomber jacket, black cargo pants, '
                                 f'chunky black sneakers. {scene}. '
                                 'Realistic cinematic photo, vertical 9:16, night, moody light, no text.',
                                 'image_urls': [ref], 'num_images': 1, 'aspect_ratio': '9:16'}, img_pick),
    ('fal-ai/flux-pro/kontext', {'prompt': f'Keep the same person, mask and clothes. {scene}. realistic cinematic photo, vertical',
                                 'image_url': ref, 'aspect_ratio': '9:16'}, img_pick)])
get(still, out + '.still.jpg')
vid_pick = lambda r: r['video']['url']
motion = scene + '. Subtle natural cinematic motion, slow camera push-in, realistic.'
vurl = first([
    ('fal-ai/minimax/hailuo-02/standard/image-to-video', {'prompt': motion, 'image_url': still, 'duration': '6'}, vid_pick),
    ('fal-ai/kling-video/v2.1/standard/image-to-video', {'prompt': motion, 'image_url': still, 'duration': '5'}, vid_pick),
    ('fal-ai/wan/v2.2-a14b/image-to-video', {'prompt': motion, 'image_url': still}, vid_pick)])
raw = out + '.raw.mp4'; get(vurl, raw)
src_d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
                                       'stream=duration', '-of', 'csv=p=0', raw]).decode().strip() or dur)
k = max(1.0, dur / src_d)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-an', '-vf', f'setpts={k:.4f}*PTS,fps=30',
                '-t', str(dur), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', out], check=True)
print('ok', out, 'src', src_d, 'stretch', k)
