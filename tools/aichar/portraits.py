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
def poll(prompt, seed, out, ref=None):
    url = 'https://image.pollinations.ai/prompt/' + urllib.parse.quote(prompt) + f'?width=576&height=1024&seed={seed}&nologo=true&model=flux'
    if ref:
        url = ('https://image.pollinations.ai/prompt/' + urllib.parse.quote(prompt) + f'?width=576&height=1024&seed={seed}&nologo=true&model=kontext&image='
               + urllib.parse.quote('https://raw.githubusercontent.com/camor2003/camor-clips/falling-into-you/' + ref, safe=''))
        print('pollinations kontext', flush=True)
    d = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=240).read()
    open(out, 'wb').write(d); time.sleep(46)
def kontext(ref, prompt, seed):
    from gradio_client import Client, handle_file
    for tok in ([TOKEN, None] if TOKEN else [None]):
        for sp in ['black-forest-labs/FLUX.1-Kontext-Dev']:
            try:
                try: c = Client(sp, hf_token=tok, verbose=False)
                except TypeError: c = Client(sp, token=tok)
                eps = c.view_api(return_format='dict', print_info=False)['named_endpoints']
                ep = '/infer' if '/infer' in eps else list(eps)[0]
                kw = {}
                for p in eps[ep]['parameters']:
                    n = p['parameter_name']
                    if 'image' in n: kw[n] = handle_file(ref)
                    elif n == 'prompt': kw[n] = prompt
                    elif n == 'seed': kw[n] = seed
                    elif 'randomize' in n: kw[n] = False
                print('kontext call', sp, 'token' if tok else 'anon', list(kw), flush=True)
                res = c.predict(api_name=ep, **kw)
                path = res[0] if isinstance(res, (list, tuple)) else res
                if isinstance(path, dict): path = path.get('path') or path.get('url')
                return path
            except Exception as e:
                print('kontext fail', 'token' if tok else 'anon', str(e)[:300], flush=True)
def fal_edit(ref, prompt):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    os.environ.setdefault('FAL_KEY', '')
    import importlib.util
    spec = importlib.util.spec_from_file_location('falmod', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fal_lib.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    url = 'https://raw.githubusercontent.com/camor2003/camor-clips/falling-into-you/' + ref
    return m.first([
        ('fal-ai/nano-banana/edit', {'prompt': prompt, 'image_urls': [url], 'num_images': 1, 'aspect_ratio': '9:16'}, lambda r: r['images'][0]['url']),
        ('fal-ai/flux-pro/kontext', {'prompt': prompt, 'image_url': url, 'aspect_ratio': '9:16'}, lambda r: r['images'][0]['url'])])
for i, v in enumerate(job['variants']):
    out = f"portraits/{job['name']}_{i+1}.jpg"
    if os.path.exists(out): continue
    if v.get('engine') == 'fal':
        u = fal_edit(v['ref'], v['prompt'])
        urllib.request.urlretrieve(u, out); print('saved', out, flush=True); continue
    p = kontext(v['ref'], v['prompt'], v.get('seed', 7)) if v.get('ref') else hf(v['prompt'], v.get('seed', 7))
    if p and os.path.exists(str(p)):
        import subprocess; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', p, out], check=True)
    else:
        if v.get('ref') and v.get('no_fallback_without_ref'):
            poll(v['prompt'], v.get('seed', 7), out, v['ref'])
        else:
            poll(v['prompt'], v.get('seed', 7), out)
    print('saved', out, flush=True)
