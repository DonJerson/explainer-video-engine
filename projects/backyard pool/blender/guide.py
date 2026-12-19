# /// script
# requires-python = ">=3.11"
# dependencies = ["imageio-ffmpeg==0.8.2"]
# ///
"""Publish the offline lookbook from the reviewed stills, or refresh them from a new render."""
import argparse
import base64
import html
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / 'docs' / 'pool-style'
FRAMES = GUIDE / 'frames'
OUTPUT = ROOT / 'output' / 'ConcreteBoat'
PILOT = ROOT / 'work' / 'pilot'


def frames():
    """Use the original plates for design details and the actual MP4 for type checks."""
    import imageio_ffmpeg
    ffmpeg = os.environ.get('FFMPEG') or shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
    FRAMES.mkdir(parents=True, exist_ok=True)

    def still(source, stem, width, frame=None):
        if not source.is_file():
            raise FileNotFoundError(f'{source} is missing. Render the pilot and looks first.')
        seek = ['-ss', f'{frame/30:.8f}'] if frame is not None else []
        subprocess.run([ffmpeg, '-loglevel','error', '-nostdin', '-y', *seek, '-i', str(source),
                        '-vf',f'scale={width}:-2:flags=lanczos', '-frames:v','1',
                        '-c:v','libwebp','-quality','92',str(FRAMES / f'{stem}.webp')],check=True)

    for look in ('reference','soft','cinema'):
        for shot in ('pool','duck'):
            name = f'{shot}-{look}'
            still(ROOT/'work'/'looks'/f'{name}.png', name, 720)
    for asset in ('Duck','Equipment','HRV','Hose','Nozzle','Trowel'):
        still(OUTPUT / 'Assets' / f'{asset}.png', asset.lower(), 640)
    for name, f in [('floor',34),('valve',137),('night',326),('reveal',551)]:
        still(OUTPUT / 'Concrete-Boat.mp4', f'shot-{name}', 540, f)
    for name, f in [('load',141),('lift',154),('flow',171),('rest',257)]:
        still(PILOT / '01-Valve' / f'{f:04}.png', f'action-{name}', 720)
    still(PILOT / '02-Night' / '0072.png','hero',900)
    still(PILOT / '03-Reveal' / '0147.png','sunset',900)


def bundle():
    """Keep the working HTML readable and create a single portable document."""
    doc = (GUIDE / 'index.html').read_text()
    fonts = ROOT.parents[1] / 'blender' / 'engine' / 'assets' / 'caption'
    doc = doc.replace('<link rel="stylesheet" href="style.css">', '<style>\n'+(GUIDE/'style.css').read_text()+'\n</style>')
    def data_url(file, mime):
        return 'data:' + mime + ';base64,' + base64.b64encode(file.read_bytes()).decode('ascii')

    doc = re.sub(r'frames/[\w-]+\.webp',lambda m:data_url(GUIDE / m[0],'image/webp'),doc)
    doc = doc.replace('../../../../blender/engine/assets/caption/Montserrat.ttf',
                      data_url(fonts/'Montserrat.ttf','font/ttf'))
    notice = '<template id="font-license">' + html.escape((fonts/'OFL.txt').read_text()) + '</template>'
    doc = doc.replace('</body>', notice + '\n</body>')
    OUTPUT.mkdir(parents=True, exist_ok=True)
    dest = OUTPUT / 'Style-Guide.html'
    dest.write_text(doc, encoding='utf8')
    print(dest)
    return dest


def pdf(doc):
    chrome = os.environ.get('CHROME') or shutil.which('google-chrome') or shutil.which('chromium')
    if not chrome:
        raise FileNotFoundError('Set CHROME to a Chromium executable, or omit --pdf.')
    with tempfile.TemporaryDirectory(prefix='pool-guide-') as tmp:
        target = Path(tmp) / 'guide.pdf'
        subprocess.run([chrome, '--headless','--disable-gpu','--no-first-run',
                        '--disable-background-networking', '--no-default-browser-check',
                        '--no-pdf-header-footer','--user-data-dir='+tmp,
                        '--print-to-pdf='+str(target), doc.as_uri()],check=True,timeout=90)
        shutil.copyfile(target, doc.with_suffix('.pdf'))
    print(doc.with_suffix('.pdf'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh',action='store_true',help='extract frames from the latest render')
    parser.add_argument('--pdf',action='store_true',help='also export the printable pages with Chrome')
    opts=parser.parse_args()
    if opts.refresh:
        frames()
    doc=bundle()
    if opts.pdf:
        pdf(doc)
