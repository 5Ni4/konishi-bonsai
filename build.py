import json
import re
import shutil
from os import getenv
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
SHOW_TIMELINE = False
PAGES = {
    "home": ("ホーム", ""),
    "bonsai": ("盆栽", "bonsai"),
    "timeline": ("年表", "timeline"),
    "roots": ("根っこ", "roots"),
    "music": ("ONGAKU", "music"),
    "videos": ("DOUGA", "videos"),
    "favorite": ("お気に入り", "favorites"),
    "anime": ("ANIME", "anime"),
    "manga": ("MANGA", "manga"),
    "books": ("HON", "books"),
    "drama": ("DORAMA", "drama"),
    "films": ("EIGA", "films"),
    "games": ("GAME", "games"),
    "other": ("SONOTA", "other"),
}
SHELF_PAGES = {"books", "anime", "manga", "drama", "films", "games", "other"}
OPEN_SHELF_TABS = {"music", "videos", "anime", "films"}
ROMANIZED_PAGES = SHELF_PAGES | {"music", "videos"}
SECTIONS = {
    "bonsai": "最近見たもの、聴いたものと、いま好きなもの。",
    "timeline": "これまでの出来事と、好きだった本・ゲーム・音楽。",
    "roots": "これを見て、影響を受けたよ。",
}
SHELF_CAPTIONS = {
    "music": "音楽とMV",
    "videos": "ゲーム実況などの動画",
    "anime": "アニメ",
    "manga": "漫画",
    "books": "本",
    "drama": "ドラマ",
    "films": "映画",
    "games": "ゲーム",
    "other": "その他",
    "favorite": "好きなキャラクターや作家",
}

# Original, decorative pixel art; no reference imagery or external assets.
FILM_SCENES = {
    "夜は短し歩けよ乙女": (
        ("#141927", [(0,0,64,32)]),
        ("#222941", [(0,21,64,11),(1,16,9,5),(5,12,3,6),(12,14,8,9),(48,16,8,9),(57,13,7,12)]),
        ("#304054", [(0,25,64,7),(10,24,7,1),(19,28,8,1),(47,26,9,1)]),
        ("#514151", [(26,9,15,12),(28,7,11,16),(24,12,19,6)]),
        ("#8e5b4d", [(29,11,9,9),(27,13,13,5)]),
        ("#0d121b", [(30,8,7,2),(29,10,9,2),(30,17,7,1),(33,18,1,10),(31,27,5,1)]),
        ("#f0a35f", [(31,12,5,5),(4,18,2,2),(14,17,2,2),(51,18,2,2),(59,16,2,2),(30,29,7,1)]),
        ("#ffe1a0", [(32,12,3,3),(8,6,1,1),(22,4,1,1),(47,7,1,1),(55,4,1,1),(41,9,1,1)]),
    ),
    "超かぐや姫！": (
        ("#15122c", [(0,0,64,32)]),
        ("#251844", [(0,19,64,13),(4,22,56,6),(13,25,38,5)]),
        ("#54356c", [(27,3,11,22),(24,6,17,16),(22,9,21,10)]),
        ("#ab7aba", [(29,5,7,17),(26,8,13,11),(24,11,17,5)]),
        ("#fbd5a6", [(29,6,7,15),(27,8,11,11),(25,11,15,5)]),
        ("#e3a8ac", [(27,14,3,3),(30,17,3,3),(35,11,3,2),(36,16,2,2)]),
        ("#75599d", [(0,27,64,5),(5,20,2,8),(4,19,4,2),(13,23,2,6),(53,20,2,8),(54,18,4,2),(60,23,2,6)]),
        ("#f4caeb", [(10,6,1,3),(9,7,3,1),(50,8,1,3),(49,9,3,1),(17,11,1,1),(45,4,1,1),(56,3,1,1),(20,22,1,1)]),
    ),
    "ペンギン・ハイウェイ": (
        ("#a5d6d7", [(0,0,64,32)]),
        ("#c1e8e3", [(0,6,64,3),(0,12,64,9),(2,25,60,3)]),
        ("#e4f4e8", [(0,0,64,4),(4,5,13,2),(8,3,7,2),(43,7,15,2),(48,5,7,2),(0,22,64,3),(0,29,64,3)]),
        ("#75b3bf", [(2,19,11,1),(10,20,13,1),(53,23,11,1),(45,26,8,1),(3,28,8,1),(48,12,13,1)]),
        ("#427985", [(14,24,6,5),(22,19,5,4),(27,13,4,4),(35,10,4,3),(40,5,3,3),(47,3,2,2)]),
        ("#315a68", [(13,23,2,2),(16,21,2,4),(19,22,2,3),(21,18,2,2),(24,17,1,3),(26,18,2,2),(27,12,1,2),(29,11,1,3),(31,12,1,2),(34,9,1,2),(36,8,1,3),(38,9,1,2),(42,4,1,2)]),
        ("#f7f8df", [(2,13,2,1),(19,7,2,1),(50,16,2,1),(57,27,2,1),(34,25,1,1)]),
    ),
}


def render_film_art(title):
    layers = FILM_SCENES.get(title)
    if layers is None:
        return ""
    pixels = "".join(
        f'<g fill="{color}">' + "".join(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>'
            for x, y, w, h in rectangles
        ) + "</g>"
        for color, rectangles in layers
    )
    return (
        '<svg class="film-art" width="64" height="32" viewBox="0 0 64 32" '
        'shape-rendering="crispEdges" aria-hidden="true" focusable="false">'
        + pixels + "</svg>"
    )


def render_tile(title, *, url="", creator="", note="", thumbnail="", anchor="", service="", art=""):
    label = f'<span class="pick-title">{escape(title)}</span>'
    attribution = f'<span class="creator">{escape(creator)}</span>' if creator else ""
    info = f'<span class="pick-info">{label}{attribution}</span>'
    if service:
        info = f'<span class="pick-service">{escape(service)}</span>{info}'
    tile_class = "pick-tile"
    if art:
        tile_class += " pick-tile-art"
        info = art + info
    if thumbnail:
        tile_class += " pick-tile-image"
        if not service:
            tile_class += " pick-tile-captioned"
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
        if not isinstance(entry, dict) or set(entry) - {"name", "url", "note", "thumbnail"}:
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


def render_navigation(pages, active, prefix, *, parent=None, shelf=False):
    links = []
    for key in pages:
        label, folder = PAGES[key]
        current = ' aria-current="page"' if key == active else ""
        if key == parent:
            current = ' aria-current="location"'
        if key == "bonsai":
            folder = PAGES["music"][1]
            if key == active:
                current = ' aria-current="location"'
        href = f"{prefix}{folder}/" if folder else prefix or "./"
        language = ' lang="ja-Latn"' if key in ROMANIZED_PAGES else ""
        if shelf and key not in OPEN_SHELF_TABS:
            links.append(
                f'<button type="button" data-shelf-coming-soon aria-controls="track-dialogue"'
                f' aria-expanded="false"{language}>{label}</button>'
            )
            continue
        links.append(f'<a href="{href}"{current}{language}>{label}</a>')
    return "\n".join(links)


def render_shelf_links(prefix):
    cards = []
    for key, caption in SHELF_CAPTIONS.items():
        label, folder = PAGES[key]
        language = ' lang="ja-Latn"' if key in ROMANIZED_PAGES else ""
        cards.append(
            f'<a class="home-link" href="{prefix}{folder}/">'
            f'<span class="home-link-title"{language}>{label}</span>'
            f'<span class="home-link-caption">{caption}</span>'
            '<span class="home-link-arrow" aria-hidden="true">→</span></a>'
        )
    return '<div class="home-links">\n' + "\n".join(cards) + "\n</div>"


def local_thumbnail(entry):
    if "thumbnail" not in entry:
        return ""
    thumbnail = entry["thumbnail"]
    if not isinstance(thumbnail, str) or not re.fullmatch(r"[a-z0-9-]+\.webp", thumbnail):
        raise ValueError("棚の画像ファイル名を確認してください")
    source = ROOT / "site" / "assets" / thumbnail
    if not source.is_file():
        raise ValueError(f"棚の画像ファイルがありません: {thumbnail}")
    revision = sha256(source.read_bytes()).hexdigest()[:12]
    return f"../assets/{thumbnail}?v={revision}"


def render_collection(page, data):
    if page in SHELF_PAGES:
        entries = [entry for entry in data.get("shelves", {}).get(page, []) if not entry.get("draft", False)]
        if not entries:
            return '<p class="empty">ゲームはこれから追加します。</p>' if page == "games" else '<p class="empty">準備中です。</p>'
        if page == "anime":
            rows = [
                f'<li><a href="{escape(entry["url"])}">{escape(entry["title"])}</a>'
                + (f'<span class="anime-year">{escape(entry["year"])} {escape(entry.get("release", ""))}</span>' if entry.get("year") else '') +
                f'<span class="anime-type" data-type="{escape(entry.get("type", ""))}">'
                f'{escape(entry.get("type", ""))}</span></li>'
                for entry in entries
            ]
            return '<ul class="anime-list" role="list">\n' + "\n".join(rows) + '</ul>'
        tiles = [
            render_tile(
                entry["title"], url=entry["url"], creator=entry.get("creator", ""), note=entry.get("note", ""),
                thumbnail=local_thumbnail(entry),
                art=render_film_art(entry["title"]) if page == "films" else "",
            )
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
                    thumbnail=local_thumbnail(entry),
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


def render_timeline(data):
    groups = []
    for key in ("books", "games", "music"):
        label, folder = PAGES[key]
        groups.append(
            f'<section class="timeline-shelf" aria-labelledby="timeline-{folder}">'
            f'<h3 id="timeline-{folder}" lang="ja-Latn">{label}</h3>'
            f'{render_collection(key, data)}'
            '</section>'
        )
    return (
        '<section class="timeline-period" aria-labelledby="timeline-undated">'
        '<h2 id="timeline-undated">時期未記録</h2>'
        '<div class="timeline-shelves">' + "\n".join(groups) + '</div></section>'
    )


def render_live_history():
    path = ROOT / "content" / "live-history.json"
    if not path.is_file():
        return ""
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not all(
        isinstance(entry, dict) and {"artist", "venue", "detail"} <= entry.keys()
        and not entry.keys() - {"artist", "venue", "detail", "title", "date", "note"}
        and all(isinstance(value, str) and value.strip() for value in entry.values())
        for entry in entries
    ):
        raise ValueError("ライブ参戦歴のアーティスト、公演地、内容を確認してください")
    if not entries:
        return ""
    rows = "".join(
        f'<li><h3>{escape(entry.get("title", entry["artist"]))}</h3>'
        f'<p>{escape(entry["artist"])} · {escape(entry["venue"])} · {escape(entry["detail"])}</p>'
        + "".join(f'<p>{escape(entry[key])}</p>' for key in ("date", "note") if key in entry)
        + '</li>' for entry in entries
    )
    return ('<div class="live-history">'
            '<button type="button" class="live-card" aria-haspopup="dialog" aria-controls="live-dialog" aria-label="LIVE 参戦歴を見る">'
            '<img src="../assets/live-guitar-pixel.png" alt="" width="34" height="64">'
            '<span class="live-speech" aria-hidden="true">LIVE 参戦歴みるか？</span></button>'
            '<dialog id="live-dialog" aria-labelledby="live-dialog-title">'
            '<div class="live-dialog-top"><h2 id="live-dialog-title">LIVE 参戦歴</h2>'
            '<form method="dialog"><button aria-label="閉じる">×</button></form></div>'
            f'<ul class="live-dialog-list" role="list">{rows}</ul></dialog></div>')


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
    featured_file = ROOT / "content" / "featured.json"
    featured = json.loads(featured_file.read_text(encoding="utf-8")) if featured_file.is_file() else []
    if not isinstance(featured, list) or not all(
        isinstance(entry, dict) and entry.keys() == {"label", "url"}
        and all(isinstance(value, str) and value.strip() for value in entry.values())
        and any(re.fullmatch(pattern, entry["url"]) for pattern in PUBLIC_URLS.values())
        for entry in featured
    ):
        raise ValueError("PICK UPの見出しと作品リンクを確認してください")
    if len({entry["url"] for entry in featured}) != len(featured):
        raise ValueError("PICK UPに同じ作品が複数入っています")
    shelf_file = ROOT / "content" / "shelves.json"
    if shelf_file.is_file():
        shelves = json.loads(shelf_file.read_text(encoding="utf-8"))
        if not isinstance(shelves, dict) or shelves.keys() - SHELF_PAGES:
            raise ValueError("本・アニメなどの棚のカテゴリを確認してください")
        for entries in shelves.values():
            if not isinstance(entries, list):
                raise ValueError("棚の作品は配列で指定してください")
            for entry in entries:
                if (not isinstance(entry, dict) or entry.keys() - {"title", "creator", "note", "url", "thumbnail", "type", "year", "release", "draft"}
                        or not isinstance(entry.get("title"), str) or not entry["title"].strip()
                        or not isinstance(entry.get("draft", False), bool)
                        or not all(isinstance(value, str) for key, value in entry.items() if key != "draft")
                        or not re.fullmatch(r"https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?:[/?#][^\s]*)?", entry.get("url", ""))):
                    raise ValueError("棚の作品名・説明・リンクを確認してください")
        data["shelves"] = shelves
    source = ROOT / "site"
    output = ROOT / "dist"
    template = (source / "index.html").read_text(encoding="utf-8")
    home = (source / "home.html").read_text(encoding="utf-8")
    section = (source / "section.html").read_text(encoding="utf-8")
    collection = (source / "collection.html").read_text(encoding="utf-8")
    player = (source / "jukebox.html").read_text(encoding="utf-8").replace(
        "{{FEATURED}}", json.dumps(featured, ensure_ascii=False).replace("<", "\\u003c")
    )
    now_playing_user = getenv("BONSAI_LISTENBRAINZ_USER", "524").strip() or "524"
    now_playing = (source / "now-playing.html").read_text(encoding="utf-8").replace(
        "{{LISTENBRAINZ_USER}}", escape(now_playing_user)
    )
    now_playing_revision = sha256((source / "assets" / "now-playing.js").read_bytes()).hexdigest()[:12]
    dialogue_template = (source / "track-dialogue.html").read_text(encoding="utf-8")
    video_portrait = (
        '<div class="track-guide-portrait" data-portrait="tv" hidden>'
        '<img src="../assets/talking-tv.webp" alt="" width="32" height="32"></div>'
    )
    section_preparation = (source / "section-preparation.html").read_text(encoding="utf-8")
    style_revision = sha256((source / "assets" / "style.css").read_bytes()).hexdigest()[:12]
    jukebox_revision = sha256((source / "assets" / "jukebox.js").read_bytes()).hexdigest()[:12]
    dialogue_revision = sha256((source / "assets" / "track-dialogue.js").read_bytes()).hexdigest()[:12]
    live_revision = sha256((source / "assets" / "live-history.js").read_bytes()).hexdigest()[:12]
    dialogue_script = f'<script defer src="../assets/track-dialogue.js?v={dialogue_revision}"></script>'
    shelf_tabs = tuple(key for key in SHELF_CAPTIONS if key != "favorite")
    shutil.copytree(source / "assets", output / "assets", dirs_exist_ok=True)
    for key, (label, folder) in PAGES.items():
        prefix = "../" if folder else ""
        heading = "最近のお気に入り" if key == "favorite" else label
        scripts = []
        if key == "music":
            scripts.append(f'<script defer src="../assets/jukebox.js?v={jukebox_revision}"></script>')
            scripts.append(f'<script defer src="../assets/live-history.js?v={live_revision}"></script>')
        if key != "home":
            scripts.append(f'<script defer src="{prefix}assets/now-playing.js?v={now_playing_revision}"></script>')
        if key in SHELF_CAPTIONS:
            scripts.append(dialogue_script)
        if key == "home":
            body = home.replace("{{TIMELINE_CAPTION}}", "これまでのこと" if SHOW_TIMELINE else "準備中")
        elif key in SECTIONS:
            if key == "bonsai":
                contents = render_shelf_links(prefix)
            elif key == "timeline" and SHOW_TIMELINE:
                contents = render_timeline(data)
            else:
                contents = section_preparation
            body = section.replace("{{HEADING}}", heading).replace(
                "{{SUMMARY}}", SECTIONS[key]
            ).replace("{{CONTENTS}}", contents)
        else:
            dialogue = dialogue_template.replace("{{VIDEO_PORTRAIT}}", video_portrait if key == "videos" else "")
            if key in SHELF_PAGES and key not in OPEN_SHELF_TABS:
                tiles = '<p class="empty">掲載準備中です。</p>'
            else:
                tiles = render_collection(key, data)
            body = (
                collection.replace("{{SHELF_NAV}}", render_navigation(shelf_tabs, key, prefix, shelf=True))
                .replace("{{HEADING}}", heading)
                .replace("{{HEADING_LANGUAGE}}", ' lang="ja-Latn"' if key in ROMANIZED_PAGES else "")
                .replace("{{UPDATED}}", updated_text if key not in SHELF_PAGES | {"favorite"} else "")
                .replace("{{PLAYER}}", player if key == "music" else "")
                .replace("{{LIVE_HISTORY}}", render_live_history() if key == "music" else "")
                .replace("{{DIALOGUE}}", dialogue)
                .replace("{{TILES}}", tiles)
            )
        page = (
            template.replace("{{BODY}}", body)
            .replace("{{ASSET_PREFIX}}", prefix)
            .replace("{{HOME_PATH}}", prefix or "./")
            .replace("{{STYLE_REVISION}}", style_revision)
            .replace("{{PAGE_TITLE}}", f"{heading}｜{SITE_TITLE}" if folder else SITE_TITLE)
            .replace("{{SITE_TITLE}}", SITE_TITLE)
            .replace("{{PAGE}}", key)
            .replace(
                "{{NAVIGATION}}",
                render_navigation(SECTIONS, key, prefix, parent="bonsai" if key in SHELF_CAPTIONS else None),
            )
            .replace("{{NOW_PLAYING}}", now_playing if key != "home" else "")
            .replace("{{SCRIPT}}", "\n  ".join(scripts))
        )
        destination = output / folder
        destination.mkdir(parents=True, exist_ok=True)
        (destination / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
