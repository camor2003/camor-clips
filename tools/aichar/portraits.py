"""Character concept portraits. usage: python portraits.py jobs/portraits/<x>.json -> portraits/<name>_<i>.jpg
Tries HF FLUX Spaces (free, HF_TOKEN), falls back to Pollinations."""
import sys, os, json, shutil, time, urllib.parse, urllib.request
job = json.load(open(sys.argv[1])); os.makedirs('portraits', exist_ok=True)
TOKEN = os.environ.get('HF_TOKEN', '').strip()
def hf(prompt, seed):
    from gradio_client import Client
    for sp in ['black-forest-labs/FLUX.1-dev', 'black-forest-labs/FLUX.1-schnell']:
        try:
            try: c = Client(sp, hf_token=TOKEN or None, verbose=False)
            except TypeError: c = Client(sp, token=TOKEN or None)
            eps = c.view_api(return_format='dict', print_info=False)['named_endpoints']
            ep = '/infer' if '/infer' in eps else list(eps)[0]
            names = [p['parameter_name'] for p in eps[ep]['parameters']]
            kw = {'prompt': prompt}
            if 'seed' in names: kw['seed'] = seed
            if 'randomize_seed' in names: kw['randomize_seed'] = False
            if 'width' in names: kw['width'] = 768
            if 'height' in names: kw['height'] = 1344
            res = c.predict(api_name=ep, **kw)
            path = res[0] if isinstance(res, (list, tuple)) else res
            if isinstance(path, dict): path = path.get('path') or path.get('url')
            print('hf ok', sp, flush=True); return path
        except Exception as e:
            print('hf fail', sp, str(e)[:300], flush=True)
def poll(prompt, seed, out):
    url = 'https://image.pollinations.ai/prompt/' + urllib.parse.quote(prompt) + f'?width=576&height=1024&seed={seed}&nologo=true&model=flux'
    d = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=240).read()
    open(out, 'wb').write(d); time.sleep(46)
for i, v in enumerate(job['variants']):
    out = f"portraits/{job['name']}_{i+1}.jpg"
    if os.path.exists(out): continue
    p = hf(v['prompt'], v.get('seed', 7))
    if p and os.path.exists(str(p)):
        import subprocess; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', p, out], check=True)
    else:
        poll(v['prompt'], v.get('seed', 7), out)
    print('saved', out, flush=True)
