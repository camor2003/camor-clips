"""Transcribe a song (vocals separated with demucs) -> words with timings. usage: transcribe.py song.flac out.json"""
import sys, json, subprocess, os, glob
song, out = sys.argv[1], sys.argv[2]
subprocess.run(['python', '-m', 'demucs', '--two-stems', 'vocals', '-o', '/tmp/sep', song], check=True)
voc = glob.glob('/tmp/sep/*/*/vocals.wav')[0]
import stable_whisper
m = stable_whisper.load_model('medium')
r = m.transcribe(voc, vad=False)
segs = [{'start': round(s.start, 2), 'end': round(s.end, 2), 'text': s.text.strip()} for s in r.segments]
json.dump({'lines': segs, 'language': r.language}, open(out, 'w'), indent=1, ensure_ascii=False)
for s in segs: print(s['start'], s['end'], s['text'])
