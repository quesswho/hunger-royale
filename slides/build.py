"""Build the presentation that the game server hosts at /slides.

Reads slides/src (deck.json for the order, deck.css, one <section> per slide)
and writes public/slides/index.html. Vite copies public/ into the client build,
so `pnpm build && pnpm start` serves the slides and the game from one server.

Usage: python3 slides/build.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "slides" / "src"
OUT = ROOT / "public" / "slides" / "index.html"

IMAGES = {
    "c44bf749d0c2618479921a120e206bfd": "arena",
    "885be63aaf5614be0f5a7b8cea59e20a": "baseline",
    "d04c2849911c70dac22d3014202c97dd": "encounters",
    "ab7b8165330f26900bc676450faf060a": "landscape",
    "4c01f7aad42480fd951af78d478c1213": "replicator",
}

FRAME_CSS = """
@font-face { font-family: 'Oswald'; src: url(fonts/Oswald.ttf); font-weight: 200 700; }
@font-face { font-family: 'Inter'; src: url(fonts/Inter.ttf); font-weight: 100 900; }
html, body { margin: 0; height: 100%; background: #07090E; overflow: hidden; }
* { margin: 0; box-sizing: border-box; }
#stage { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: 0 0; }
#stage > section { position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden; display: none !important; }
#stage > section.active { display: flex !important; }
aside { display: none !important; }
ul { margin: 0; }
x-shape { display: block; }
x-shape[kind=arrow-right] { clip-path: polygon(0 30%, 60% 30%, 60% 0, 100% 50%, 60% 100%, 60% 70%, 0 70%); }
iframe.embed { position: absolute; border: 0; background: transparent; }
iframe.live { flex: 1; width: 100%; border: 1px solid #2B3347; border-radius: 20px; background: #0F172A; }
body.presenter { background: #0B0E15; }
body.presenter #stage { left: 24px; top: 70px; }
#pnotes { display: none; }
body.presenter #pnotes { display: flex; flex-direction: column; gap: 14px; position: fixed; right: 24px; top: 24px; bottom: 24px;
  width: 36%; font: 400 22px/1.5 Inter, Arial, sans-serif; color: #EDE9E0; }
#pnotes .bar { display: flex; justify-content: space-between; font-weight: 600; color: #FF8F5E; font-size: 20px; }
#pnotes .text { flex: 1; overflow-y: auto; background: #151A26; border: 1px solid #2B3347; border-radius: 12px; padding: 20px 24px; }
#pnotes .next { font-size: 18px; color: #A9B1C4; }
#nav { position: fixed; right: 18px; bottom: 14px; display: flex; gap: 10px; align-items: center;
  font: 600 14px Inter, Arial, sans-serif; color: #A9B1C4; opacity: 0.25; transition: opacity 0.2s; z-index: 10; }
#nav:hover { opacity: 1; }
#nav button { font: inherit; color: #EDE9E0; background: #1A2030; border: 1px solid #2B3347; border-radius: 8px;
  padding: 6px 12px; cursor: pointer; }
"""

NAV_JS = """
const slides = [...document.querySelectorAll('#stage > section')];
const stage = document.getElementById('stage');
const count = document.getElementById('count');
let cur = 0;
const presenter = new URLSearchParams(location.search).has('presenter');
if (presenter) document.body.classList.add('presenter');
const chan = 'BroadcastChannel' in window ? new BroadcastChannel('hunger-royale-slides') : null;
const t0 = Date.now();
function fit() {
  if (presenter) {
    const s = Math.min((innerWidth * 0.6 - 48) / 1920, (innerHeight - 100) / 1080);
    stage.style.transform = `scale(${s})`;
    return;
  }
  const s = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = `scale(${s}) translate(-50%, -50%)`;
}
function notesFor(k) { const a = slides[k] && slides[k].querySelector('aside'); return a ? a.textContent : ''; }
function title(k) { const h = slides[k] && slides[k].querySelector('h1, h2'); return h ? h.textContent : ''; }
setInterval(() => {
  const el = document.getElementById('ptime'); if (!el) return;
  const m = Math.floor((Date.now() - t0) / 60000), sec = Math.floor((Date.now() - t0) / 1000) % 60;
  el.textContent = `${m}:${String(sec).padStart(2, '0')}`;
}, 1000);
function show(i, broadcast = true) {
  cur = Math.max(0, Math.min(slides.length - 1, i));
  if (broadcast && chan) chan.postMessage(cur);
  if (presenter) {
    document.getElementById('ptext').textContent = notesFor(cur);
    document.getElementById('pslide').textContent = `Slide ${cur + 1} / ${slides.length}`;
    document.getElementById('pnext').textContent = cur + 1 < slides.length ? `Next: ${title(cur + 1)}` : 'Last slide';
  }
  slides.forEach((el, k) => el.classList.toggle('active', k === cur));
  count.textContent = `${cur + 1} / ${slides.length}`;
  history.replaceState(null, '', `#${cur + 1}`);
}
addEventListener('resize', fit);
if (chan) chan.onmessage = (e) => show(e.data, false);
addEventListener('keydown', (e) => {
  if (['ArrowRight', 'PageDown', ' ', 'Enter'].includes(e.key)) { e.preventDefault(); show(cur + 1); }
  else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(e.key)) { e.preventDefault(); show(cur - 1); }
  else if (e.key === 'Home') show(0);
  else if (e.key === 'End') show(slides.length - 1);
  else if (e.key === 'p' || e.key === 'P') { window.open(location.pathname + '?presenter' + location.hash, 'presenter', 'width=1400,height=850'); }
  else if (e.key === 'f' || e.key === 'F') {
    if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen();
  }
});
document.getElementById('prev').onclick = () => show(cur - 1);
document.getElementById('next').onclick = () => show(cur + 1);
// Same-origin live page: zoom in for the lobby (big QR code), out for the match.
setInterval(() => {
  document.querySelectorAll('iframe.live').forEach((f) => {
    try {
      const doc = f.contentDocument;
      const z = doc.querySelector('canvas') ? '0.9' : '1.3';
      if (doc.documentElement.style.zoom !== z) doc.documentElement.style.zoom = z;
    } catch (e) {}
  });
}, 500);
fit();
show((parseInt(location.hash.slice(1), 10) || 1) - 1);
"""


def embed_to_iframe(match: re.Match) -> str:
    style, page = match.group(1), match.group(2)
    srcdoc = page.replace("&", "&amp;").replace('"', "&quot;")
    return f'<iframe class="embed" sandbox="allow-scripts" style="{style}" srcdoc="{srcdoc}" title="Live arena animation"></iframe>'


def main() -> None:
    deck = json.loads((SRC / "deck.json").read_text())
    css = (SRC / "deck.css").read_text()
    sections = []
    for sid in deck["order"]:
        html = (SRC / f"{sid}.html").read_text()
        html = re.sub(r'<x-embed style="([^"]*)">(.*?)</x-embed>', embed_to_iframe, html, flags=re.S)
        for blob, name in IMAGES.items():
            html = html.replace(f"/_blob/{blob}", f"img/{name}.png")
        sections.append(html.strip())
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{deck["title"]}</title>
<style>{FRAME_CSS}
{css}</style>
</head>
<body>
<div id="stage">
{chr(10).join(sections)}
</div>
<div id="pnotes"><div class="bar"><span id="pslide"></span><span id="ptime">0:00</span></div><div class="text" id="ptext"></div><div class="next" id="pnext"></div></div>
<div id="nav"><button id="prev" aria-label="Previous slide">&#8592;</button><span id="count"></span><button id="next" aria-label="Next slide">&#8594;</button></div>
<script>{NAV_JS}</script>
</body>
</html>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(sections)} slides)")


if __name__ == "__main__":
    main()
