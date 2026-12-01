import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLATFORMS = {
    "youtube": (
        "動画",
        "YouTube",
        r"https://(?:www\.)?youtube\.com/(?:watch\?v=|shorts/)[A-Za-z0-9_-]{11}",
    ),
    "apple_music": (
        "曲",
        "Apple Music",
        r"https://music\.apple\.com/[a-z]{2}/(?:song|album)/(?:[^/?#]+/)?\d+(?:\?i=\d+)?",
    ),
}


def render_pick(pick, url_pattern):
    if set(pick) - {"title", "creator", "url", "note"}:
        raise ValueError("掲載項目に未対応のフィールドがあります")
    title, creator, url = (pick[key] for key in ("title", "creator", "url"))
    note = pick.get("note", "")
    if not all(isinstance(value, str) and value.strip() for value in (title, creator, url)):
        raise ValueError("タイトル、投稿者・アーティスト、リンクは必須です")
    if not re.fullmatch(url_pattern, url) or any(char.isspace() for char in url):
        raise ValueError(f"作品の公開URLを確認してください: {url}")
    rendered_note = f'<p class="note">{escape(note)}</p>' if note.strip() else ""
    return (
        f'<li class="pick"><a href="{escape(url)}">'
        f'<span class="pick-title">{escape(title)}</span><span aria-hidden="true">↗</span></a>'
        f'<p class="creator">{escape(creator)}</p>{rendered_note}</li>'
    )


def render_shelf(key, picks):
    label, service, url_pattern = PLATFORMS[key]
    if len({item["url"] for item in picks}) != len(picks):
        raise ValueError(f"{service}の掲載リンクが重複しています")
    if picks:
        items = "\n".join(render_pick(item, url_pattern) for item in picks)
        contents = f'<ul class="pick-list">\n{items}\n</ul>'
    else:
        empty = {"youtube": "おすすめの動画は準備中です。", "apple_music": "おすすめの曲は準備中です。"}
        contents = f'<p class="empty">{empty[key]}</p>'
    return (
        f'<section class="shelf" id="{key}"><h3>{label}<span>{service}</span></h3>'
        f"{contents}</section>"
    )


def main():
    data = json.loads((ROOT / "content" / "picks.json").read_text(encoding="utf-8"))
    if set(data) != {"updated", *PLATFORMS}:
        raise ValueError("公開用データのフィールドを確認してください")
    updated = date.fromisoformat(data["updated"])
    updated_text = (
        f'<p class="updated">更新 <time datetime="{updated.isoformat()}">'
        f"{updated.year}年{updated.month}月{updated.day}日</time></p>"
    )
    shelves = "\n".join(render_shelf(key, data[key]) for key in PLATFORMS)
    source = ROOT / "site"
    output = ROOT / "dist"
    template = (source / "index.html").read_text(encoding="utf-8")
    if not (source / "assets" / "bonsai.webp").is_file():
        raise FileNotFoundError("盆栽の画像がありません")
    shutil.copytree(source / "assets", output / "assets", dirs_exist_ok=True)
    (output / "index.html").write_text(
        template.replace("{{UPDATED}}", updated_text).replace("{{SHELVES}}", shelves),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
