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
SERVICE_NAMES = {"youtube": "YouTube", "spotify": "Spotify"}
VIDEO_CATEGORIES = {"gaming", "other", "music"}
PROFILE_CATEGORIES = ("characters", "creators")
SPOTIFY_THUMBNAIL = r"https://(?:i\.scdn\.co|image-cdn-ak\.spotifycdn\.com)/image/[a-f0-9]{40}"
SITE_TITLE = "524の盆栽"
PAGES = {
    "home": ("ホーム", ""),
    "music": ("ONGAKU", "music"),
    "videos": ("DOUGA", "videos"),
    "favorite": ("お気に入り", "favorites"),
    "anime": ("ANIME", "anime"),
    "manga": ("MANGA", "manga"),
    "books": ("HON", "books"),
    "drama": ("DORAMA", "drama"),
    "films": ("EIGA", "films"),
    "other": ("SONOTA", "other"),
}
SHELF_PAGES = {"books", "anime", "manga", "drama", "films", "other"}
ROMANIZED_PAGES = SHELF_PAGES | {"music", "videos"}


def render_tile(title, *, url="", creator="", note="", thumbnail="", anchor="", service=""):
    label = f'<span class="pick-title">{escape(title)}</span>'
    attribution = f'<span class="creator">{escape(creator)}</span>' if creator else ""
    info = f'<span class="pick-info">{label}{attribution}</span>'
    if service:
        info = f'<span class="pick-service">{escape(service)}</span>{info}'
    tile_class = "pick-tile"
    if thumbnail:
        tile_class += " pick-tile-image"
        info = (
            f'<img class="pick-thumb" src="{escape(thumbnail)}" alt="" loading="lazy" '
            f'decoding="async" referrerpolicy="no-referrer">{info}'
        )
    if url:
        tile = f'<a class="{tile_class}" href="{escape(url)}">{info}</a>'
    else:
        tile = f'<div class="{tile_class}">{info}</div>'
    rendered_note = f'<p class="note">{escape(note)}</p>' if note.strip() else ""
    tile_id = f' id="{anchor}"' if anchor else ""
    return f'<li class="pick"{tile_id}>{tile}{rendered_note}</li>'


def render_pick(platform, pick, anchor):
    title, creator, url = (pick[field] for field in ("title", "creator", "url"))
    note = pick.get("note", "")
    if not all(isinstance(value, str) and value.strip() for value in (title, creator, url)):
        raise ValueError("タイトル、投稿者・アーティスト、リンクは必須です")
    match = re.fullmatch(PUBLIC_URLS[platform], url)
    if not match or any(char.isspace() for char in url):
        raise ValueError(f"作品の公開URLを確認してください: {url}")
    thumbnail = pick.get("thumbnail", "")
    if platform == "youtube":
        video_id = match.group("video_id")
        thumbnail = f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"
    return render_tile(
        title, url=url, creator=creator, note=note, thumbnail=thumbnail,
        anchor=anchor, service=SERVICE_NAMES[platform],
    )


def validate_items(key, entries):
    fields = {"title", "creator", "url", "note", "recent", "favorite"}
    if key == "youtube":
        fields.add("category")
    if key == "spotify":
        fields.add("thumbnail")
    urls = set()
    for entry in entries:
        if set(entry) - fields:
            raise ValueError("掲載項目に未対応のフィールドがあります")
        if entry["url"] in urls:
            raise ValueError(f"掲載リンクが重複しています: {entry['url']}")
        urls.add(entry["url"])
        if key == "youtube" and entry.get("category", "other") not in VIDEO_CATEGORIES:
            raise ValueError("YouTubeの掲載カテゴリを確認してください")
        if "thumbnail" in entry:
            thumbnail = entry["thumbnail"]
            if not isinstance(thumbnail, str) or not re.fullmatch(SPOTIFY_THUMBNAIL, thumbnail):
                raise ValueError("Spotifyのジャケット画像URLを確認してください")
        if not all(isinstance(entry.get(flag, False), bool) for flag in ("recent", "favorite")):
            raise ValueError("recent と favorite には真偽値を指定してください")
        if not entry.get("recent", True) and not entry.get("favorite", False):
            raise ValueError("作品は「ONGAKU」「DOUGA」「最近のお気に入り」のいずれかに掲載してください")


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
    for key, (label, folder) in PAGES.items():
        if key == "favorite":
            continue
        current = ' aria-current="page"' if key == active else ""
        href = f"{prefix}{folder}/" if folder else prefix or "./"
        language = ' lang="ja-Latn"' if key in ROMANIZED_PAGES else ""
        links.append(f'<a href="{href}"{current}{language}>{label}</a>')
    return "\n".join(links)


def render_collection(page, data):
    if page in SHELF_PAGES:
        entries = data.get("shelves", {}).get(page, [])
        if not entries:
            return '<p class="empty">準備中です。</p>'
        tiles = [
            render_tile(entry["title"], creator=entry.get("creator", ""), note=entry.get("note", ""))
            for entry in entries
        ]
        return '<ul class="pick-list" role="list">\n' + "\n".join(tiles) + "\n</ul>"
    tiles = []
    remaining_anchors = VIDEO_CATEGORIES.copy()
    for platform in PUBLIC_URLS:
        for entry in data[platform]:
            category = entry.get("category", "other") if platform == "youtube" else "music"
            if page == "favorite":
                include = entry.get("favorite", False)
            else:
                include = entry.get("recent", True) and (category == "music") == (page == "music")
            if not include:
                continue
            anchor = category if category in remaining_anchors else ""
            remaining_anchors.discard(category)
            tiles.append(render_pick(platform, entry, anchor))
    if page == "favorite":
        for category in PROFILE_CATEGORIES:
            for index, entry in enumerate(data.get(category, [])):
                tiles.append(render_tile(
                    entry["name"],
                    url=entry.get("url", ""),
                    note=entry.get("note", ""),
                    anchor=category if index == 0 else "",
                ))
    if not tiles:
        message = {
            "music": "聴いた曲はこれから追加します。",
            "videos": "観た動画はこれから追加します。",
            "favorite": "お気に入りはこれから追加します。",
        }[page]
        return f'<p class="empty">{message}</p>'
    return '<ul class="pick-list" role="list">\n' + "\n".join(tiles) + '\n</ul>'


def main():
    data = json.loads((ROOT / "content" / "picks.json").read_text(encoding="utf-8"))
    required_fields = {"updated", *PUBLIC_URLS}
    if not required_fields <= data.keys() or data.keys() - required_fields - set(PROFILE_CATEGORIES):
        raise ValueError("公開用データのフィールドを確認してください")
    updated = date.fromisoformat(data["updated"])
    updated_text = (
        f'<p class="updated">更新 <time datetime="{updated.isoformat()}">'
        f"{updated.year}年{updated.month}月{updated.day}日</time></p>"
    )
    for platform in PUBLIC_URLS:
        validate_items(platform, data[platform])
    for category in PROFILE_CATEGORIES:
        validate_favorites(data.get(category, []))
    shelf_file = ROOT / "content" / "shelves.json"
    if shelf_file.is_file():
        shelves = json.loads(shelf_file.read_text(encoding="utf-8"))
        if not isinstance(shelves, dict) or shelves.keys() - SHELF_PAGES:
            raise ValueError("本・アニメなどの棚のカテゴリを確認してください")
        for entries in shelves.values():
            if not isinstance(entries, list):
                raise ValueError("棚の作品は配列で指定してください")
            for entry in entries:
                if (not isinstance(entry, dict) or entry.keys() - {"title", "creator", "note"}
                        or not isinstance(entry.get("title"), str) or not entry["title"].strip()
                        or not all(isinstance(value, str) for value in entry.values())):
                    raise ValueError("棚の作品名と説明を確認してください")
        data["shelves"] = shelves
    source = ROOT / "site"
    output = ROOT / "dist"
    template = (source / "index.html").read_text(encoding="utf-8")
    home = (source / "home.html").read_text(encoding="utf-8")
    collection = (source / "collection.html").read_text(encoding="utf-8")
    player = (source / "jukebox.html").read_text(encoding="utf-8")
    style_revision = sha256((source / "assets" / "style.css").read_bytes()).hexdigest()[:12]
    shutil.copytree(source / "assets", output / "assets", dirs_exist_ok=True)
    for key, (label, folder) in PAGES.items():
        prefix = "../" if folder else ""
        heading = "最近のお気に入り" if key == "favorite" else label
        body = home if key == "home" else (
            collection.replace("{{HEADING}}", heading)
            .replace("{{HEADING_LANGUAGE}}", ' lang="ja-Latn"' if key in ROMANIZED_PAGES else "")
            .replace("{{UPDATED}}", updated_text if key not in SHELF_PAGES | {"favorite"} else "")
            .replace("{{PLAYER}}", player if key == "music" else "")
            .replace("{{TILES}}", render_collection(key, data))
        )
        page = (
            template.replace("{{BODY}}", body)
            .replace("{{ASSET_PREFIX}}", prefix)
            .replace("{{HOME_PATH}}", prefix or "./")
            .replace("{{STYLE_REVISION}}", style_revision)
            .replace("{{PAGE_TITLE}}", f"{heading}｜{SITE_TITLE}" if folder else SITE_TITLE)
            .replace("{{SITE_TITLE}}", SITE_TITLE)
            .replace("{{PAGE}}", key)
            .replace("{{NAVIGATION}}", render_navigation(key, prefix))
            .replace("{{SCRIPT}}", '<script defer src="../assets/jukebox.js"></script>' if key == "music" else "")
        )
        destination = output / folder
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
