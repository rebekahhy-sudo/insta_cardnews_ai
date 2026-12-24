"""cards/blog-NN/cards.json + Unsplash 사진 -> cards/blog-NN/card-1..5.png (1080x1350)
python3 cards/build.py search 2   카드마다 사진 후보를 candidates.png로 모아 보기
python3 cards/build.py 2          cards.json의 "photo"에 적은 사진 id로 카드 만들기 (비어 있으면 빈 자리)
"""
import html
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1350px;background:#faf5ea;color:#2b2622;font-family:"Apple SD Gothic Neo",sans-serif;word-break:keep-all;position:relative}
.photo{height:770px;background:#ddd3c2 center/cover}
.text{padding:52px 80px 0}
.label{font-size:32px;font-weight:700;color:#a4553c;margin-bottom:18px}
h1{font-size:68px;line-height:1.28;font-weight:800;letter-spacing:-2px;margin-bottom:24px}
p{font-size:38px;line-height:1.6}
footer{position:absolute;left:80px;right:80px;bottom:36px;display:flex;justify-content:space-between;font-size:24px;color:#75695c}
"""


def api(path, **params):
    env = ROOT / ".env"
    lines = env.read_text(encoding="utf-8").splitlines() if env.exists() else []
    key = next((l.split("=", 1)[1].strip(" \"'") for l in lines if l.startswith("UNSPLASH_ACCESS_KEY=")), "")
    if not key:
        sys.exit(".env 파일의 UNSPLASH_ACCESS_KEY= 뒤에 Unsplash Access Key를 넣어 주세요.")
    req = Request(f"https://api.unsplash.com{path}?{urlencode(params)}",
                  headers={"Authorization": f"Client-ID {key}", "Accept-Version": "v1"})
    with urlopen(req, timeout=30) as r:
        return json.load(r)


def shoot(page, out, w, h):
    out.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "page.html"
        src.write_text(f'<!DOCTYPE html><meta charset="utf-8">{page}', encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
                        f"--window-size={w},{h}", f"--screenshot={out}", src.as_uri()],
                       check=True, capture_output=True, timeout=90)
    assert out.exists(), f"{out.name} 생성 실패"


def search(folder, cards):
    rows = ""
    for i, c in enumerate(cards, 1):
        found = api("/search/photos", query=c["query"], per_page=8, content_filter="high")["results"]
        rows += f"<h3>{i}. {html.escape(c['query'])}</h3><div style='display:flex;gap:8px'>" + "".join(
            f"<div style='width:240px;font:15px monospace'><img src='{html.escape(p['urls']['small'])}' "
            f"style='width:240px;height:190px;object-fit:cover'><br>{p['id']}</div>" for p in found) + "</div>"
    shoot(rows, folder / "candidates.png", 2000, 290 * len(cards))


def fetch(folder, pid):
    """사진과 작가 이름을 한 번만 내려받아 저장."""
    img, credit = folder / f"photo-{pid}.jpg", folder / f"photo-{pid}.txt"
    if not (img.exists() and credit.exists()):
        p = api(f"/photos/{pid}")
        api(f"/photos/{pid}/download")  # Unsplash API 약관: 사진을 쓸 때 다운로드를 알려야 함
        with urlopen(p["urls"]["raw"] + "&w=1080&h=770&fit=crop&fm=jpg&q=90", timeout=60) as r:
            img.write_bytes(r.read())
        credit.write_text(p["user"]["name"], encoding="utf-8")
    return img, credit.read_text(encoding="utf-8")


def build(folder, cards):
    def card(i, c):
        style = credit = ""
        if c["photo"]:
            img, name = fetch(folder, c["photo"])
            style, credit = f"background-image:url('{img.as_uri()}')", f"Photo by {name} on Unsplash"
        t = {k: html.escape(c[k]).replace("\n", "<br>") for k in ("label", "title", "body")}
        shoot(f"""<style>{CSS}</style><div class="photo" style="{style}"></div>
<div class="text"><div class="label">{t['label']}</div><h1>{t['title']}</h1><p>{t['body']}</p></div>
<footer><span>BEKAHNOTE  {i}/{len(cards)}</span><span>{html.escape(credit)}</span></footer>""",
              folder / f"card-{i}.png", 1080, 1350)
        print(f"{folder.name}/card-{i}.png 생성")

    with ThreadPoolExecutor(3) as pool:  # 크롬을 한 번에 3개까지만
        list(pool.map(card, range(1, len(cards) + 1), cards))


args = sys.argv[1:]
run = search if args[:1] == ["search"] else build
folder = ROOT / f"cards/blog-{int(args[-1]):02d}"
run(folder, json.loads((folder / "cards.json").read_text(encoding="utf-8")))
