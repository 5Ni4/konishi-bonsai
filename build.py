import json
import re
import shutil
from datetime import date
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
PUBLIC_URLS = {
    "youtube": r"https://(?:www\.)?youtube\.com/(?:watch\?v=|shorts/)(?P<video_id>[A-Za-z0-9_-]{11})",
    "spotify": r"https://open\.spotify\.com/track/[A-Za-z0-9]{22}",
}
CATEGORIES = {
    "gaming": "ゲーム実況",
    "other": "その他",
    "music": "音楽",
}
FAVORITE_CATEGORIES = {
    "characters": "キャラクター",
    "creators": "作家さん",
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
    match = re.fullmatch(PUBLIC_URLS[platform], url)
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
    pick_class = "pick pick-track" if platform == "spotify" else "pick"
    return (
        f'<li class="{pick_class}"><a href="{escape(url)}">'
        f'{thumbnail}<span class="pick-info"><span class="pick-title">{escape(title)}</span>'
        f'<span class="creator">{escape(creator)}</span></span></a>'
        f'{rendered_note}</li>'
    )


def render_favorite(entry):
    name = f'<span class="pick-title">{escape(entry["name"])}</span>'
    info = f'<span class="pick-info">{name}</span>'
    url = entry.get("url", "")
    if url:
        info = f'<a class="favorite-link" href="{escape(url)}">{info}</a>'
    note = entry.get("note", "")
    rendered_note = f'<p class="note">{escape(note)}</p>' if note.strip() else ""
    return f'<li class="pick">{info}{rendered_note}</li>'


def render_category(category, heading, picks):
    items = "\n".join(picks)
    return (
        f'<section class="category" id="{category}"><h3>{heading}</h3>'
        f'<ul class="pick-list">\n{items}\n</ul></section>'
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
        if key == "youtube" and entry.get("category", "other") not in CATEGORIES:
            raise ValueError("YouTubeの掲載カテゴリを確認してください")
        if not all(isinstance(entry.get(flag, False), bool) for flag in COLLECTIONS):
            raise ValueError("recent と favorite には真偽値を指定してください")
        if not entry.get("recent", True) and not entry.get("favorite", False):
            raise ValueError("作品は「最近見たもの」か「最近のお気に入り」のどちらかに掲載してください")


def validate_favorites(entries):
    if not isinstance(entries, list):
        raise ValueError("キャラクター・作家さんの掲載データは配列で指定してください")
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) - {"name", "url", "note"}:
            raise ValueError("キャラクター・作家さんの掲載項目を確認してください")
        name, url, note = (entry.get(field, "") for field in ("name", "url", "note"))
        if not all(isinstance(value, str) for value in (name, url, note)) or not name.strip():
            raise ValueError("キャラクター・作家さんには名前を指定してください")
        if url:
            if "\\" in url or not url.isprintable() or any(char.isspace() for char in url):
                raise ValueError("キャラクター・作家さんの公開URLを確認してください")
            link = urlsplit(url)
            if link.scheme != "https" or not link.hostname or link.username is not None:
                raise ValueError("キャラクター・作家さんの公開URLを確認してください")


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
    categories = {category: [] for category in CATEGORIES}
    for entry in data["youtube"]:
        if entry.get(key, default):
            categories[entry.get("category", "other")].append(("youtube", entry))
    for entry in data["spotify"]:
        if entry.get(key, default):
            categories["music"].append(("spotify", entry))
    sections = [
        render_category(category, CATEGORIES[category], (render_pick(platform, item) for platform, item in picks))
        for category, picks in categories.items()
        if picks
    ]
    if key == "favorite":
        for category, heading in FAVORITE_CATEGORIES.items():
            entries = data.get(category, [])
            if entries:
                sections.append(render_category(category, heading, map(render_favorite, entries)))
    if not sections:
        if key == "favorite":
            return (
                '<div class="empty favorite-empty"><p>お気に入りはこれから追加します。</p>'
                '<a href="../#picks">最近見たものへ</a></div>'
            )
        return '<p class="empty">おすすめの動画と曲は準備中です。</p>'
    return "\n".join(sections)


def main():
    data = json.loads((ROOT / "content" / "picks.json").read_text(encoding="utf-8"))
    required_fields = {"updated", *PUBLIC_URLS}
    if not required_fields <= data.keys() or data.keys() - required_fields - FAVORITE_CATEGORIES.keys():
        raise ValueError("公開用データのフィールドを確認してください")
    updated = date.fromisoformat(data["updated"])
    updated_text = (
        f'<p class="updated">更新 <time datetime="{updated.isoformat()}">'
        f"{updated.year}年{updated.month}月{updated.day}日</time></p>"
    )
    for platform in PUBLIC_URLS:
        validate_items(platform, data[platform])
    for category in FAVORITE_CATEGORIES:
        validate_favorites(data.get(category, []))
    source = ROOT / "site"
    output = ROOT / "dist"
    template = (source / "index.html").read_text(encoding="utf-8")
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
            .replace("{{CATEGORIES}}", render_collection(key, data))
        )
        destination = output / folder
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
