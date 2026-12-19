"""Word timings for captions, with no internet.

Usage:
  python3 lumiva_auto/align.py <audio.mp3> "<script text>" <out.words.json>

How: ffmpeg finds where the voice is speaking (silence detection); the script's
words are spread over the speaking time by their length, so pauses at commas and
full stops line up with the real gaps. Good enough for TikTok-style captions.

If faster-whisper and its model can be downloaded (huggingface.co allowed), use
--whisper instead: it gives true word times and also works for clips where a real
person is talking (no script needed; pass "" as the script).
"""
import json, re, subprocess, sys


def speech_spans(audio):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', audio, '-af', 'silencedetect=noise=-35dB:d=0.18', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', audio],
                               capture_output=True, text=True).stdout.strip())
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', out)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
    spans, t = [], 0.0
    for s, e in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        if s > t + 0.05:
            spans.append((t, s))
        t = e
    if t < dur - 0.05:
        spans.append((t, dur))
    return spans or [(0.0, dur)]


def align(audio, script):
    words = re.sub(r'\[[^\]]*\]', ' ', script).split()
    spans = speech_spans(audio)
    total = sum(b - a for a, b in spans)
    weights = [len(w) + 2 for w in words]
    W = float(sum(weights))

    def real(x):  # speech-time -> real time
        for a, b in spans:
            if x <= b - a:
                return a + x
            x -= b - a
        return spans[-1][1]
    res, acc = [], 0.0
    for w, k in zip(words, weights):
        s = acc / W * total; acc += k; e = acc / W * total
        res.append([w, round(real(s + 0.01), 2), round(real(e - 0.01), 2)])
    return res


def whisper(audio):
    from faster_whisper import WhisperModel
    m = WhisperModel('base.en', compute_type='int8')
    segs, _ = m.transcribe(audio, word_timestamps=True)
    return [[x.word.strip(), round(x.start, 2), round(x.end, 2)] for s in segs for x in s.words]


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--whisper']
    res = whisper(a[0]) if '--whisper' in sys.argv else align(a[0], a[1])
    json.dump(res, open(a[2], 'w'))
    print(len(res), 'words', res[:4])
