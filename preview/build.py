"""posts/blog-NN.md + images/ -> preview/blog-NN.html.
Run: python3 preview/build.py        (모든 글)
     python3 preview/build.py 6 7    (6번, 7번 글만)

새 글(6번부터)의 이미지 이름 규칙: images/blog-NN-thumb.png, blog-NN-a.png, blog-NN-b.png
본문 A/B가 들어갈 소제목 번호는 prompts/blog-NN-prompts.md의 '본문 이미지 A: "1. ..."' 제목에서 읽어요.
"""
import html
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
G = "Gemini_Generated_Image"
# 1~5번은 이름 규칙 이전에 받은 이미지라 직접 짝지어 둠: post number -> (thumbnail, {subheading: body image})
PAIRS = {
    1: (f"{G}_d65db58f681c1456.png", {1: f"{G}.png", 3: f"{G} (1).png"}),
    2: (f"{G} (2).png", {1: f"{G} (3).png", 3: f"{G} (4).png"}),
    3: (f"{G} (5).png", {1: f"{G} (6).png", 3: f"{G} (7).png"}),
    4: (f"{G} (8).png", {1: f"{G} (9).png", 2: f"{G} (10).png"}),
    5: (f"{G} (11).png", {1: f"{G} (12).png", 3: f"{G} (13).png"}),
}

CSS = """
body{margin:0;background:#f3f1ec;font-family:-apple-system,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;color:#222}
main{max-width:680px;margin:0 auto;background:#fff;padding:0 0 48px}
.thumb{width:100%;display:block}
article{padding:8px 28px}
h1{font-size:26px;line-height:1.4;margin:28px 0 24px}
h2{font-size:20px;margin:40px 0 16px;padding-left:10px;border-left:4px solid #b5654a}
p{font-size:16px;line-height:1.85;margin:0 0 18px}
ul{font-size:16px;line-height:1.85}
hr{border:0;border-top:1px solid #e6e2da;margin:36px 0}
figure{margin:0 0 20px}figure img{width:100%;border-radius:6px;display:block}
.photo-slot{border:2px dashed #cfc8bb;border-radius:6px;padding:28px 16px;text-align:center;color:#8a8275;font-size:14px;margin:0 0 20px}
mark{background:#fff1a8;padding:0 2px}
a{color:#b5654a}
"""


def pairs_for(n):
    if n in PAIRS:
        return PAIRS[n]
    prompts = (ROOT / f"prompts/blog-{n:02d}-prompts.md").read_text(encoding="utf-8")
    body = {int(sec): f"blog-{n:02d}-{ab.lower()}.png"
            for ab, sec in re.findall(r'본문 이미지 ([AB]): "(\d+)\.', prompts)}
    return f"blog-{n:02d}-thumb.png", body


def img_tag(name, cls="", alt=""):
    if (ROOT / "images" / name).exists():
        return f'<img class="{cls}" src="../images/{quote(name)}" alt="{alt}">'
    return f'<div class="photo-slot">🖼 이미지를 넣을 자리<br><code>images/{html.escape(name)}</code></div>'


def inline(text):
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return re.sub(r"\[([^\]]+)\](?!\()", r"<mark>[\1]</mark>", t)  # [ ] = 채워야 할 자리


def build(n):
    thumb, body_imgs = pairs_for(n)
    md = (ROOT / f"posts/blog-{n:02d}.md").read_text(encoding="utf-8")
    out, section, placed = [], None, set()
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = block.strip().splitlines()
        first = lines[0]
        if first == "---":
            out.append("<hr>")
        elif first.startswith("# "):
            out.append(f"<h1>{inline(first[2:])}</h1>")
        elif first.startswith("## "):
            m = re.match(r"(\d+)\.", first[3:])
            section = int(m.group(1)) if m else None
            out.append(f"<h2>{inline(first[3:])}</h2>")
        elif first.startswith("📷"):
            if section in body_imgs and section not in placed:
                out.append(f"<figure>{img_tag(body_imgs[section])}</figure>")
                placed.add(section)
            else:
                out.append(f'<div class="photo-slot">{inline(first)}<br>직접 찍은 사진 자리</div>')
        elif all(l.startswith("- ") for l in lines):
            out.append("<ul>" + "".join(f"<li>{inline(l[2:])}</li>" for l in lines) + "</ul>")
        else:
            out.append("<p>" + "<br>".join(inline(l) for l in lines) + "</p>")
    assert placed == set(body_imgs), f"blog-{n:02d}: 본문 이미지 자리를 못 찾음 {set(body_imgs) - placed}"
    title = re.sub(r"^# ", "", md.splitlines()[0])
    page = f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>미리보기 - {html.escape(title)}</title><style>{CSS}</style></head>
<body><main>{img_tag(thumb, "thumb", "썸네일")}
<article>
{chr(10).join(out)}
</article></main></body></html>
"""
    (ROOT / f"preview/blog-{n:02d}.html").write_text(page, encoding="utf-8")


nums = [int(a) for a in sys.argv[1:]] or sorted(
    int(p.stem[5:]) for p in (ROOT / "posts").glob("blog-[0-9][0-9].md"))
for n in nums:
    build(n)
    print(f"preview/blog-{n:02d}.html 생성")
