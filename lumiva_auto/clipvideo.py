"""Edit supplier (CJ) clips into a Lumiva vertical video (1080x1920, ~15-25 s) with CC0 music.

python3 lumiva_auto/clipvideo.py job.json
job.json = {
  "out": "assets/videos/lumiva/<key>.mp4",
  "p": "09",                                   # product number (catalog.json)
  "hook": "Miss summer? Wear it.",            # shown over the first 3 s
  "name": "Starfish Earrings", "price": "About $18",
  "segments": [["/path/clip1.mp4", 2.0, 4.0], ["/path/clip2.mp4", 0.5, 3.5]],   # [file, start s, length s]
  "crop": {"/path/clip1.mp4": [x, y, w, h]},   # optional: crop away supplier logos/text (pixels of the source)
  "track": 0,
  "voiceover": "path/to/voice.mp3",           # optional AI voiceover (only for clips with NO voice); music is lowered under it
  "words": "assets/voice/<key>.words.json",    # captions: [[word, start_s, end_s], ...] (ElevenLabs word timings, or a transcript of the clips' own speech)
  "words_offset": 0.4,                         # seconds to shift the words (0.4 = the voiceover delay; 0 for keep_audio speech)
  "keep_audio": false                          # true = keep the clips' own sound (someone talking) with the music quiet underneath
}
Before using keep_audio, check the clips really contain speech (listen/transcribe); many CJ clips are muted or have only music.
Rules: total 12-25 s; each segment 2-5 s; never keep frames with supplier logos, watermarks, Chinese text or other shops' names (crop or skip).
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import F, LO, DM, bal, CR, DK, GD, WH, REPO
from slideshow import TRACKS

W, H, FPS = 1080, 1920, 30


def overlay_top(hook, path):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = 76
    while True:
        f = F(LO, s, 600); ls = bal(d, hook, f, 900)
        if len(ls) <= 3: break
        s -= 2
    lh = int(s * 1.18); bh = 70 + lh * len(ls)
    d.rounded_rectangle((60, 150, W - 60, 150 + bh), 36, fill=(28, 20, 16, 215)); y = 185
    for l in ls:
        d.text((W // 2, y), l, font=f, fill=WH, anchor='ma'); y += lh
    d.text((W // 2, 150 + bh + 26), 'L U M I V A', font=F(DM, 30, 600), fill=(255, 255, 255, 230), anchor='ma')
    im.save(path)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import promo


def overlay_end(name, price, path):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 1380, W - 60, 1800), 36, fill=(246, 239, 229, 240))
    d.rectangle((480, 1420, 600, 1426), fill=GD); s = 64
    while len(bal(d, name, F(LO, s, 600), 880)) > 2: s -= 2
    y = 1450
    for l in bal(d, name, F(LO, s, 600), 880):
        d.text((W // 2, y), l, font=F(LO, s, 600), fill=DK, anchor='ma'); y += int(s * 1.15)
    d.text((W // 2, y + 14), f'{price} · Free tracked shipping', font=F(DM, 40, 700), fill=DK, anchor='ma')
    d.text((W // 2, y + 74), 'Shop: link in bio / caption', font=F(DM, 32, 400), fill=DK, anchor='ma')
    if promo.card():
        d.text((W // 2, y + 124), promo.card(), font=F(DM, 32, 700), fill=GD, anchor='ma')
    im.save(path)


def caption_pngs(words, offset, total, tmp):
    """TikTok-style captions: 1-3 words at a time, the word being spoken in gold. Returns [(png, start, end)]."""
    import re
    ws = [(re.sub(r'\[[^\]]*\]', '', w).strip(), float(a) + offset, float(b) + offset) for w, a, b in words]
    ws = [w for w in ws if w[0] and w[1] < total]
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) == 3 or w[0][-1] in '.,!?…' or len(' '.join(x[0] for x in cur)) > 18:
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    out = []; f = F(DM, 74, 800)
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else min(ch[-1][2] + 0.6, total)
        for wi, (w, a, b) in enumerate(ch):
            im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            texts = [x[0] for x in ch]; widths = [d.textlength(t, font=f) for t in texts]; sp = d.textlength(' ', font=f) * 1.7
            x = (W - (sum(widths) + sp * (len(texts) - 1))) / 2; y = 1190
            for k, t in enumerate(texts):
                col = (240, 196, 110) if k == wi else (255, 255, 255)
                d.text((x, y), t, font=f, fill=col, stroke_width=7, stroke_fill=(20, 14, 10))
                x += widths[k] + sp
            pth = f'{tmp}/cap_{ci}_{wi}.png'; im.save(pth)
            end = ch[wi + 1][1] if wi + 1 < len(ch) else nxt
            out.append((pth, a, max(end, a + 0.12)))
    return out


def main(job):
    j = json.load(open(job)); segs = j['segments']; crop = j.get('crop', {})
    total = sum(float(s[2]) for s in segs)
    if not 8 <= total <= 30: sys.exit(f'total {total}s: keep it between 12 and 25 s')
    tmp = tempfile.mkdtemp(); overlay_top(j['hook'], f'{tmp}/top.png'); overlay_end(j['name'], j['price'], f'{tmp}/end.png')
    args = ['ffmpeg', '-y', '-loglevel', 'error']; fc = []
    for i, (f, st, ln) in enumerate(segs):
        args += ['-ss', str(st), '-t', str(ln), '-i', f]
        c = crop.get(f); cf = f'crop={c[2]}:{c[3]}:{c[0]}:{c[1]},' if c else ''
        fc.append(f'[{i}:v]{cf}fps={FPS},setsar=1,split[a{i}][b{i}];'
                  f'[a{i}]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=10,scale={W}:{H}[bg{i}];'
                  f'[b{i}]scale={W}:{H}:force_original_aspect_ratio=decrease[fg{i}];'
                  f'[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,format=yuv420p,setsar=1,trim=duration={ln},setpts=PTS-STARTPTS[v{i}]')
    n = len(segs)
    fc.append(''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0[cat]')
    tr, st = TRACKS[j.get('track', 0) % len(TRACKS)]
    args += ['-i', f'{tmp}/top.png', '-i', f'{tmp}/end.png', '-ss', str(st), '-t', f'{total:.2f}', '-i', f'{REPO}/assets/music/{tr}']
    e0 = max(total - 4.5, 3.2)
    caps = []
    if j.get('words'):
        wsrc = j['words']
        if isinstance(wsrc, str):
            wsrc = json.load(open(wsrc if wsrc.startswith('/') else f'{REPO}/{wsrc}'))
        caps = caption_pngs(wsrc, float(j.get('words_offset', 0.4 if j.get('voiceover') else 0)), total, tmp)
    last = 'vbase'
    fc.append(f'[cat][{n}:v]overlay=0:0:enable=\'lt(t,3)\'[t1];[t1][{n+1}:v]overlay=0:0:enable=\'gte(t,{e0:.2f})\'[{last}]')
    extra_inputs = []
    base_idx = n + 3 + (1 if j.get('voiceover') else 0)
    for k, (pth, a, b) in enumerate(caps):
        extra_inputs += ['-i', pth]
        nm = f'c{k}'
        fc.append(f'[{last}][{base_idx + k}:v]overlay=0:0:enable=\'between(t,{a:.2f},{b:.2f})\'[{nm}]'); last = nm
    fc.append(f'[{last}]null[vout]')
    if j.get('voiceover'):
        args_vo = j['voiceover']
        fc.append(f'[{n+3}:a]adelay=400|400,aresample=44100,aformat=channel_layouts=stereo,loudnorm=I=-15:TP=-1.5,apad[vo]')
        fc.append(f'[{n+2}:a]volume=0.16,afade=t=in:d=0.4[bgm]')
        fc.append(f'[vo][bgm]amix=inputs=2:duration=shortest:normalize=0,atrim=duration={total:.2f},afade=t=out:st={total-1.2:.2f}:d=1.2[aud]')
    elif j.get('keep_audio'):
        parts = []
        for i, (f, st, ln) in enumerate(segs):
            has = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip()
            if has:
                fc.append(f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=duration={ln},asetpts=PTS-STARTPTS[sa{i}]')
            else:
                fc.append(f'anullsrc=r=44100:cl=stereo,atrim=duration={ln}[sa{i}]')
            parts.append(f'[sa{i}]')
        fc.append(''.join(parts) + f'concat=n={n}:v=0:a=1,loudnorm=I=-16:TP=-1.5[voice]')
        fc.append(f'[{n+2}:a]volume=0.18,afade=t=in:d=0.4[bgm]')
        fc.append(f'[voice][bgm]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={total-1.5:.2f}:d=1.5[aud]')
    else:
        fc.append(f'[{n+2}:a]afade=t=in:d=0.4,afade=t=out:st={total-1.5:.2f}:d=1.5[aud]')
    out = j['out'] if j['out'].startswith('/') else f'{REPO}/{j["out"]}'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if j.get('voiceover'):
        args += ['-i', j['voiceover'] if j['voiceover'].startswith('/') else f'{REPO}/{j["voiceover"]}']
    args += extra_inputs
    args += ['-filter_complex', ';'.join(fc), '-map', '[vout]', '-map', '[aud]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21',
             '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-t', f'{total:.2f}', out]
    subprocess.run(args, check=True); print('OK', out, f'{total:.1f}s')


if __name__ == '__main__':
    main(sys.argv[1])
