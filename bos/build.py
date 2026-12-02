"""Build Book of Strangers episodes: bos/episodes/<slug>.json -> episodes/<slug>/{index.html,episode.json}.
Usage: python bos/build.py            (all)   |   python bos/build.py bos-02-regret
"""
import html, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "bos" / "template.html").read_text()
E = html.escape

def scene(s):
    t, d = s["type"], s.get("dur", 5)
    if t == "hook":
        body = f'<p>{E(s["text"])}</p>'
        return f'  <section class="scene hook" data-dur="{d}">{body}</section>'
    if t == "question":
        opens = f'<div class="opens" data-step>{E(s["opens"])}</div>' if s.get("opens") else ""
        return (f'  <section class="scene" data-dur="{d}"><div class="paper"><div class="ptitle">{E(s["book"])}</div>'
                f'<div class="question">{E(s["text"])}</div>{opens}</div></section>')
    if t == "lines":
        lines = "".join(f'<div class="line">{E(x)}</div>' for x in s["lines"])
        sign = f'<div class="sign" data-step>{E(s["sign"])}</div>' if s.get("sign") else ""
        return (f'  <section class="scene" data-dur="{d}" data-lead="0.9"><div class="paper"><div class="maybe">{E(s.get("label","Maybe yours is…"))}</div>'
                f'{lines}{sign}</div></section>')
    if t == "statement":
        ps = "".join(f'<p class="{c}" data-step>{E(x)}</p>' for c, x in s["lines"])
        return f'  <section class="scene stmt" data-dur="{d}">{ps}</section>'
    if t == "end":
        return (f'  <section class="scene end" data-dur="{d}" data-lead="0.3"><div class="wm" data-step>The Book of Strangers</div>'
                f'<div class="rule" data-step></div><div class="tag" data-step>{E(s["tag"])}</div>'
                f'<div class="cta" data-step>{E(s["cta"])}</div><div class="link" data-step>{E(s["link"])}</div></section>')
    raise ValueError(t)

def build(src):
    ep = json.loads(src.read_text())
    out = ROOT / "episodes" / ep["slug"]; out.mkdir(parents=True, exist_ok=True)
    page = TPL.replace("__TITLE__", E(ep["title"])).replace("__SCENES__", "\n".join(scene(s) for s in ep["scenes"]))
    (out / "index.html").write_text(page)
    meta = {k: v for k, v in ep.items() if k != "scenes"}
    meta["voiceover"] = [s["vo"] for s in ep["scenes"]]
    (out / "episode.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print("built", ep["slug"], len(ep["scenes"]), "scenes")

if __name__ == "__main__":
    srcs = sorted((ROOT / "bos" / "episodes").glob("*.json"))
    want = set(sys.argv[1:])
    for s in srcs:
        if not want or s.stem in want:
            build(s)
