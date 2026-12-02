"""Align known lyrics to the song -> lines.json with start/end of every lyric line.
usage: python align.py <audio> <lyrics.txt> <out lines.json>"""
import json, sys, subprocess
import stable_whisper
audio, lyr, out = sys.argv[1:4]
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', audio, '-ac', '1', '-ar', '16000', 'song16.wav'], check=True)
# isolate vocals for better alignment (demucs), fall back to full mix
src = 'song16.wav'
try:
    subprocess.run(['python', '-m', 'demucs', '--two-stems', 'vocals', '-n', 'htdemucs', '-o', 'sep', audio], check=True)
    import glob
    v = glob.glob('sep/htdemucs/*/vocals.wav')[0]
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', v, '-ac', '1', '-ar', '16000', 'vocals16.wav'], check=True)
    src = 'vocals16.wav'
except Exception as e:
    print('demucs failed, using mix', e)
lines = [l.strip() for l in open(lyr, encoding='utf-8') if l.strip()]
model = stable_whisper.load_model('medium')
res = model.align(src, '\n'.join(lines), language='en', original_split=True)
words = [{'word': w.word, 'start': round(w.start, 2), 'end': round(w.end, 2)} for s in res.segments for w in s.words]
segs = [{'text': s.text.strip(), 'start': round(s.start, 2), 'end': round(s.end, 2)} for s in res.segments]
json.dump({'source': src, 'lines': segs, 'words': words}, open(out, 'w'), ensure_ascii=False, indent=1)
print(len(segs), 'lines aligned')
for s in segs: print(s)
