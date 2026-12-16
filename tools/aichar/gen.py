"""Generate one still of the masked CAMOR character with Pollinations (free, no key)
and animate it into a short clip (slow push-in + handheld drift + light flicker).
usage: python gen.py "<scene prompt>" <seed> <dur> <out.mp4> [motion]
"""
import sys, time, urllib.parse, urllib.request, subprocess, os
CHAR = ("cinematic film still, realistic photo, a mysterious male singer wearing a smooth matte black "
        "full-face mask with no features and a black oversized hoodie with the hood up, ")
STYLE = (", moody night, shallow depth of field, 35mm film grain, high detail, dramatic soft light, "
         "vertical composition, no text, no watermark")
scene, seed, dur, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
motion = sys.argv[5] if len(sys.argv) > 5 else 'in'
img = out + '.jpg'
url = ('https://image.pollinations.ai/prompt/' + urllib.parse.quote(CHAR + scene + STYLE) +
       f'?width=576&height=1024&seed={seed}&nologo=true&model=flux')
for attempt in range(8):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=240) as r:
            data = r.read()
        if len(data) > 20000:
            open(img, 'wb').write(data); break
        print('small response', len(data))
    except Exception as e:
        print('retry', attempt, e, flush=True)
    time.sleep(50)
else:
    sys.exit('image generation failed')
FPS = 30; n = int(dur * FPS) + 2
z = {'in': "zoom='1.0+0.10*on/%d'" % n, 'out': "zoom='1.10-0.10*on/%d'" % n}[motion]
vf = (f"crop=iw*0.92:ih*0.92:iw*0.04:0,scale=1620:2880:force_original_aspect_ratio=increase:flags=lanczos,crop=1620:2880,unsharp=5:5:0.8,"
      f"zoompan={z}:x='iw/2-(iw/zoom/2)+6*sin(on/17)':y='ih/2-(ih/zoom/2)+5*cos(on/23)':d={n}:s=1080x1920:fps={FPS},"
      f"eq=brightness='0.015*sin(2*PI*t*0.7)':eval=frame")
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-i', img, '-vf', vf, '-t', str(dur),
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', out], check=True)
print('ok', out)
time.sleep(46)  # pollinations: 1 request / 45 s
