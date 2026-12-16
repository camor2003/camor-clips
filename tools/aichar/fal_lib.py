"""Masked CAMOR character -> real AI video clip via fal.ai (needs env FAL_KEY).
usage: python fal_gen.py "<scene/action prompt>" <dur> <out.mp4>
1) master character image (created once, saved to tools/aichar/master.jpg, reused as reference)
2) scene still with the same character (image edit with reference)
3) image-to-video (6 s), stretched/cut to <dur>
"""
import sys, os, json, time, urllib.request, subprocess
KEY = os.environ.get('FAL_KEY', '').strip()
HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, 'master.jpg')
MASTER_URL = 'https://raw.githubusercontent.com/camor2003/camor-clips/falling-into-you/tools/aichar/master.jpg'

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

