"""Film anim/<page>.html (window.snap(t) -> JPEG data URL) into a silent MP4. Usage: render.py page.html out.mp4 seconds [fps]"""
import sys,base64,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
page,out,dur=Path(sys.argv[1]).resolve(),sys.argv[2],float(sys.argv[3]); fps=int(sys.argv[4]) if len(sys.argv)>4 else 30
ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(fps),'-c:v','mjpeg','-i','-','-c:v','libx264','-crf','15','-preset','medium','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':200,'height':200}); pg.goto(page.as_uri())
    for i in range(round(dur*fps)): ff.stdin.write(base64.b64decode(pg.evaluate(f'snap({i/fps},.95)').split(',')[1]))
    b.close()
ff.stdin.close(); sys.exit(ff.wait())
