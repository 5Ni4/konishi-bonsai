import json
import re
import shutil
from datetime import date
from hashlib import sha256
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLATFORMS = {
    "youtube": (
        "動画",
        "YouTube",
        r"https://(?:www\.)?youtube\.com/(?:watch\?v=|shorts/)(?P<video_id>[A-Za-z0-9_-]{11})",
    ),
    "apple_music": (
        "曲",
        "Apple Music",
        r"https://music\.apple\.com/[a-z]{2}/(?:song|album)/(?:[^/?#]+/)?\d+(?:\?i=\d+)?",
    ),
}
YOUTUBE_CATEGORIES = {
    "gaming": "ゲーム実況",
    "other": "その他",
    "music": "音楽",
}
COLLECTIONS = {
    "recent": ("最近見たもの", True, ""),
    "favorite": ("最近のお気に入り", False, "favorites"),
}


def render_pick(platform, pick):
    title, creator, url = (pick[field] for field in ("title", "creator", "url"))
    note = pick.get("note", "")
    if not all(isinstance(value, str) and value.strip() for value in (title, creator, url)):
        raise ValueError("タイトル、投稿者・アーティスト、リンクは必須です")
    match = re.fullmatch(PLATFORMS[platform][2], url)
    if not match or any(char.isspace() for char in url):
        raise ValueError(f"作品の公開URLを確認してください: {url}")
    thumbnail = ""
    if platform == "youtube":
        video_id = match.group("video_id")
        thumbnail = (
            f'<img class="pick-thumb" src="https://i.ytimg.com/vi/{video_id}/mqdefault.jpg" '
            'width="320" height="180" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer">'
        )
    rendered_note = f'<p class="note">{escape(note)}</p>' if note.strip() else ""
    return (
        f'<li class="pick"><a href="{escape(url)}">'
        f'{thumbnail}<span class="pick-info"><span class="pick-title">{escape(title)}</span>'
        f'<span class="creator">{escape(creator)}</span></span><span aria-hidden="true">↗</span></a>'
        f'{rendered_note}</li>'
    )


def render_list(platform, picks):
    items = "\n".join(render_pick(platform, item) for item in picks)
    return f'<ul class="pick-list">\n{items}\n</ul>'


def render_shelf(key, picks):
    label, service, _ = PLATFORMS[key]
    if not picks:
        empty_messages = {
            "youtube": "おすすめの動画は準備中です。",
            "apple_music": "おすすめの曲は準備中です。",
        }
        contents = f'<p class="empty">{empty_messages[key]}</p>'
    elif key == "youtube":
        groups = []
        for category, heading in YOUTUBE_CATEGORIES.items():
            entries = [item for item in picks if item.get("category", "other") == category]
            if entries:
                groups.append(
                    f'<div class="category category-{category}"><h4>{heading}</h4>'
                    f'{render_list(key, entries)}</div>'
                )
        contents = '<div class="video-categories">' + "\n".join(groups) + '</div>'
    else:
        contents = render_list(key, picks)
    return (
        f'<section class="shelf" id="{key}"><h3>{label}<span>{service}</span></h3>'
        f"{contents}</section>"
    )


def validate_items(key, entries):
    fields = {"title", "creator", "url", "note", "recent", "favorite"}
    if key == "youtube":
        fields.add("category")
    urls = set()
    for entry in entries:
        if set(entry) - fields:
            raise ValueError("掲載項目に未対応のフィールドがあります")
        if entry["url"] in urls:
            raise ValueError(f"掲載リンクが重複しています: {entry['url']}")
        urls.add(entry["url"])
        if key == "youtube" and entry.get("category", "other") not in YOUTUBE_CATEGORIES:
            raise ValueError("YouTubeの掲載カテゴリを確認してください")
        if not all(isinstance(entry.get(flag, False), bool) for flag in COLLECTIONS):
            raise ValueError("recent と favorite には真偽値を指定してください")
        if not entry.get("recent", True) and not entry.get("favorite", False):
            raise ValueError("作品は「最近見たもの」か「最近のお気に入り」のどちらかに掲載してください")


def render_navigation(active, prefix):
    links = []
    for key, (label, _, folder) in COLLECTIONS.items():
        if key == active:
            links.append(f'<a href="#picks" aria-current="page">{label}</a>')
            continue
        href = f'{prefix}{folder}/#picks' if folder else "../#picks"
        links.append(f'<a href="{href}">{label}</a>')
    return "\n".join(links)


def render_collection(key, data):
    _, default, _ = COLLECTIONS[key]
    shelves = [
        (platform, [entry for entry in data[platform] if entry.get(key, default)])
        for platform in PLATFORMS
    ]
    if key == "favorite":
        shelves = [(platform, entries) for platform, entries in shelves if entries]
        if not shelves:
            return (
                '<div class="empty favorite-empty"><p>お気に入りはこれから追加します。</p>'
                '<a href="../#picks">最近見たものへ <span aria-hidden="true">↗</span></a></div>'
            )
    return "\n".join(render_shelf(platform, entries) for platform, entries in shelves)


def main():
    data = json.loads((ROOT / "content" / "picks.json").read_text(encoding="utf-8"))
    if set(data) != {"updated", *PLATFORMS}:
        raise ValueError("公開用データのフィールドを確認してください")
    updated = date.fromisoformat(data["updated"])
    updated_text = (
        f'<p class="updated">更新 <time datetime="{updated.isoformat()}">'
        f"{updated.year}年{updated.month}月{updated.day}日</time></p>"
    )
    for platform in PLATFORMS:
        validate_items(platform, data[platform])
    source = ROOT / "site"
    output = ROOT / "dist"
    template = (source / "index.html").read_text(encoding="utf-8")
    if not (source / "assets" / "bonsai-alcove.webp").is_file():
        raise FileNotFoundError("盆栽の画像がありません")
    style_revision = sha256((source / "assets" / "style.css").read_bytes()).hexdigest()[:12]
    shutil.copytree(source / "assets", output / "assets", dirs_exist_ok=True)
    for key, (label, _, folder) in COLLECTIONS.items():
        prefix = "../" if folder else ""
        page = (
            template.replace("{{ASSET_PREFIX}}", prefix)
            .replace("{{STYLE_REVISION}}", style_revision)
            .replace("{{COLLECTION}}", label)
            .replace("{{NAVIGATION}}", render_navigation(key, prefix))
            .replace("{{UPDATED}}", updated_text)
            .replace("{{SHELVES}}", render_collection(key, data))
        )
        destination = output / folder
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
