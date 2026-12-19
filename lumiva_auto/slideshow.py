"""Turn a 10-slide square carousel into a vertical TikTok video with CC0 music.
python3 lumiva_auto/slideshow.py <slides_dir> <out.mp4> [track_index]
python3 lumiva_auto/slideshow.py --files <out.mp4> <track_index> <img1> <img2> ...   (any square slides, e.g. Etsy assets/squares/<id>/1..9.jpg + assets/endcards/<id>.jpg)
Used because TikTok sometimes rejects public PHOTO posts; video posts keep working.
"""
import subprocess, sys, glob, os
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
TRACKS = [('holizna-1-jazz.mp3', 38.8), ('holizna-2-jazz.mp3', 42.7), ('holizna-3-jazz.mp3', 47.5), ('holizna-4-jazz.mp3', 75.8),
          ('holizna-busted-jazz.mp3', 61.4), ('holizna-vintage.mp3', 68.3), ('holizna-fire-place.mp3', 35.5)]
D, X = 2.6, 0.4  # seconds per slide, crossfade


def make(src, out, ti=0):
    make_files(sorted(glob.glob(f'{src}/carousel_*.jpg'))[:10], out, ti)


def make_files(fs, out, ti=0):
    fs = list(fs)[:10]
    assert len(fs) >= 3, 'need slides'
    n = len(fs); total = n * D - (n - 1) * X
    args = ['ffmpeg', '-y', '-loglevel', 'error']
    for f in fs:
        args += ['-loop', '1', '-t', str(D), '-i', f]
    tr, st = TRACKS[ti % len(TRACKS)]
    args += ['-ss', str(st), '-t', str(total), '-i', f'{REPO}/assets/music/{tr}']
    fc = []
    for i in range(n):
        fc.append(f'[{i}:v]scale=1080:1080,setsar=1,split[a{i}][b{i}];[a{i}]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=12,scale=1080:1920[bg{i}];[bg{i}][b{i}]overlay=0:420,fps=30,format=yuv420p[v{i}]')
    last = 'v0'; off = 0
    for i in range(1, n):
        off += D - X
        fc.append(f'[{last}][v{i}]xfade=transition=fade:duration={X}:offset={off:.2f}[x{i}]'); last = f'x{i}'
    fc.append(f'[{n}:a]afade=t=in:d=0.5,afade=t=out:st={total-1.5:.2f}:d=1.5[aud]')
    args += ['-filter_complex', ';'.join(fc), '-map', f'[{last}]', '-map', '[aud]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21',
             '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-t', f'{total:.2f}', out]
    subprocess.run(args, check=True)


if __name__ == '__main__':
    if sys.argv[1] == '--files':
        make_files(sys.argv[4:], sys.argv[2], int(sys.argv[3])); sys.exit()
    make(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 0)
