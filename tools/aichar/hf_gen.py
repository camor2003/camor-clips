"""Free masked-character video via Hugging Face ZeroGPU Spaces (needs env HF_TOKEN).
usage: python hf_gen.py "<scene prompt>" <seed> <dur> <out.mp4>
still: Pollinations (free) -> video: public Wan / LTX image-to-video Space -> stretched to <dur>.
"""
import sys, os, json, subprocess, urllib.parse, urllib.request, time, shutil
from gradio_client import Client, handle_file
TOKEN = os.environ.get('HF_TOKEN', '').strip()
HERE = os.path.dirname(os.path.abspath(__file__))
CHAR = open(os.path.join(HERE, 'character.txt')).read().strip()
scene, seed, dur, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
RAW = scene.startswith('RAW:')
if RAW: scene = scene[4:].strip()
still = out + '.still.jpg'

def pollinations():
    url = ('https://image.pollinations.ai/prompt/' + urllib.parse.quote(
        'realistic cinematic film still, ' + ('' if RAW else CHAR + ', ') + scene +
        ', moody night, 35mm film, high detail, vertical, no text') + f'?width=576&height=1024&seed={seed}&nologo=true&model=flux')
    for a in range(6):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=240).read()
            if len(d) > 20000:
                open(still + '.raw', 'wb').write(d)
                subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', still + '.raw', '-vf', 'crop=iw:ih*0.93:0:0', still], check=True)
                return
        except Exception as e:
            print('pollinations retry', e, flush=True)
        time.sleep(50)
    raise SystemExit('still failed')

def client(space):
    try: return Client(space, hf_token=TOKEN or None, verbose=False)
    except TypeError: return Client(space, token=TOKEN or None)

def find_video(res):
    if isinstance(res, str) and os.path.exists(res) and res.lower().endswith(('.mp4', '.webm', '.mov')): return res
    if isinstance(res, dict):
        for v in res.values():
            r = find_video(v)
            if r: return r
    if isinstance(res, (list, tuple)):
        for v in res:
            r = find_video(v)
            if r: return r
    return None

MOTION = scene + ('. Natural subtle realistic motion, tears slowly rolling down, slow cinematic push-in, no morphing.' if RAW else
                  '. The masked man moves naturally and slowly, subtle cinematic camera push-in, realistic, no morphing.')
SPACES = ['zerogpu-aoti/wan2-2-fp8da-aoti-faster', 'r3gm/wan2-2-fp8da-aoti-preview',
          'Lightricks/ltx-video-distilled', 'multimodalart/wan2-1-fast']

def try_space(space):
    c = client(space)
    api = c.view_api(return_format='dict', print_info=False)
    eps = api.get('named_endpoints', {})
    print(space, 'endpoints:', {k: [p.get('parameter_name') for p in v.get('parameters', [])] for k, v in eps.items()}, flush=True)
    cand = [k for k, v in eps.items() if any('image' in (p.get('parameter_name') or '') for p in v.get('parameters', []))]
    cand.sort(key=lambda k: (0 if 'generate' in k or 'video' in k else 1))
    for ep in cand:
        kw = {}
        for p in eps[ep]['parameters']:
            n = (p.get('parameter_name') or '').lower()
            if 'image' in n and 'end' not in n and 'last' not in n: kw[p['parameter_name']] = handle_file(still)
            elif 'negative' in n: continue
            elif 'prompt' in n: kw[p['parameter_name']] = MOTION
            elif 'duration' in n or n in ('seconds',): kw[p['parameter_name']] = 5
            elif n == 'height': kw[p['parameter_name']] = 832
            elif n == 'width': kw[p['parameter_name']] = 480
            elif 'randomize' in n: kw[p['parameter_name']] = False
            elif n == 'seed': kw[p['parameter_name']] = int(seed)
            elif 'mode' == n: kw[p['parameter_name']] = 'image-to-video'
        print('call', space, ep, list(kw), flush=True)
        res = c.predict(api_name=ep, **kw)
        v = find_video(res)
        print('result', str(res)[:300], flush=True)
        if v: return v
    raise RuntimeError('no video endpoint')

pollinations()
vid = None
for sp in SPACES:
    try:
        vid = try_space(sp)
        if vid: print('video from', sp); break
    except Exception as e:
        print('space failed', sp, str(e)[:400], flush=True)
if not vid: raise SystemExit('all spaces failed')
raw = out + '.raw.mp4'; shutil.copy(vid, raw)
src_d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
                                       'stream=duration', '-of', 'csv=p=0', raw]).decode().strip() or dur)
k = max(1.0, dur / src_d)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', raw, '-an', '-vf',
                f'setpts={k:.4f}*PTS,minterpolate=fps=30:mi_mode=blend,scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920',
                '-t', str(dur), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', out], check=True)
print('ok', out, 'src', src_d, 'stretch', k)
