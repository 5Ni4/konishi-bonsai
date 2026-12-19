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
    "timeline": "好きな作品を、発表された年でたどる。",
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

# The 32-color film-pixel-*.png files in site/assets are the original artwork.
FILM_POSTERS = {"harbor", "broom", "rail", "comet", "lantern", "summer"}


def render_film_poster(entry):
    title = escape(entry["title"])
    url = escape(entry["url"])
    poster = entry.get("poster", "")
    if poster not in FILM_POSTERS:
        return render_tile(entry["title"], url=entry["url"])
    asset = f"film-pixel-{poster}.png"
    revision = sha256((ROOT / "site" / "assets" / asset).read_bytes()).hexdigest()[:12]
    return (
        f'<li class="pick"><a class="pick-tile film-poster film-poster--{poster}" href="{url}">'
        f'<img class="film-poster-art" src="../assets/{asset}?v={revision}" width="44" height="58" alt="">'
        f'<span class="pick-title film-poster-title">{title}</span>'
        '<span class="film-poster-arrow" aria-hidden="true">↗</span></a></li>'
    )


def render_tile(title, *, url="", creator="", note="", thumbnail="", anchor="", service=""):
    label = f'<span class="pick-title">{escape(title)}</span>'
    attribution = f'<span class="creator">{escape(creator)}</span>' if creator else ""
    info = f'<span class="pick-info">{label}{attribution}</span>'
    if service:
        info = f'<span class="pick-service">{escape(service)}</span>{info}'
    tile_class = "pick-tile"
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
    flags = ("recent", "favorite", "music_first", "music_last")
    fields = {"title", "creator", "url", "note", *flags}
    if key == "youtube":
        fields.update(("category", "vocaloid_year", "vocaloid_source"))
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
        if "vocaloid_year" in entry:
            year = entry["vocaloid_year"]
            if (key != "youtube" or entry.get("category") != "music"
                    or type(year) is not int or not 2000 <= year <= date.today().year):
                raise ValueError("ボカロ年表には曲の初出年を指定してください")
        if "vocaloid_source" in entry and ("vocaloid_year" not in entry or not re.fullmatch(
                r"https://www\.nicovideo\.jp/watch/sm[0-9]+", entry["vocaloid_source"])):
            raise ValueError("ボカロ年表の初出元URLを確認してください")
        if "thumbnail" in entry:
            thumbnail = entry["thumbnail"]
            if not isinstance(thumbnail, str) or not re.fullmatch(SPOTIFY_THUMBNAIL, thumbnail):
                raise ValueError("Spotifyのジャケット画像URLを確認してください")
        if not all(isinstance(entry.get(flag, False), bool) for flag in flags):
            raise ValueError("recent、favorite、music_first、music_last には真偽値を指定してください")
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


def spread_music_picks(picks):
    by_artist = {}
    for pick in picks:
        by_artist.setdefault(pick[1]["creator"], []).append(pick)

    slots = []
    for artist, tracks in by_artist.items():
        # Give each artist a stable starting point and spread their tracks across the shelf.
        offset = sha256(artist.encode()).digest()[0] / 256
        tracks.sort(key=lambda pick: sha256(pick[1]["url"].encode()).digest())
        for index, pick in enumerate(tracks):
            slots.append(((index + offset) / len(tracks), pick))
    return [pick for _, pick in sorted(slots, key=lambda slot: slot[0])]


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
        if page == "films":
            return '<ul class="pick-list film-poster-list" role="list">\n' + "\n".join(map(render_film_poster, entries)) + "\n</ul>"
        tiles = [
            render_tile(
                entry["title"], url=entry["url"], creator=entry.get("creator", ""), note=entry.get("note", ""),
                thumbnail=local_thumbnail(entry),
            )
            for entry in entries
        ]
        return '<ul class="pick-list" role="list">\n' + "\n".join(tiles) + "\n</ul>"
    picks = []
    for platform in PUBLIC_URLS:
        for entry in data[platform]:
            category = entry.get("category", "other") if platform == "youtube" else "music"
            if page == "favorite":
                include = entry.get("favorite", False)
            else:
                include = entry.get("recent", True) and (category == "music") == (page == "music")
            if include:
                picks.append((platform, entry, category))
    if page == "music":
        picks = sorted(
            spread_music_picks(picks),
            key=lambda pick: (not pick[1].get("music_first", False), pick[1].get("music_last", False)),
        )

    tiles = []
    remaining_anchors = VIDEO_CATEGORIES.copy()
    for platform, entry, category in picks:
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


def render_vocaloid_timeline(data):
    years = {}
    for entry in data["youtube"]:
        if "vocaloid_year" in entry:
            years.setdefault(entry["vocaloid_year"], []).append(entry)

    groups = []
    for year, entries in sorted(years.items()):
        cards = []
        for entry in entries:
            title = escape(entry["title"])
            original = entry.get("vocaloid_source")
            source = (f'<a class="vocaloid-source" href="{escape(original)}" '
                      f'aria-label="{title}のニコニコ初出">初出</a>') if original else ""
            cards.append(
                f'<li class="vocaloid-track"><a class="vocaloid-track-link" href="{escape(entry["url"])}">'
                f'<span class="vocaloid-track-title">{title}</span>'
                f'<span class="vocaloid-track-artist">{escape(entry["creator"])}</span></a>{source}</li>'
            )
        groups.append(
            f'<section class="vocaloid-year" aria-labelledby="vocaloid-{year}">'
            f'<h3 id="vocaloid-{year}">{year}年</h3>'
            '<ul class="vocaloid-tracks" role="list">' + "".join(cards) + '</ul></section>'
        )
    return (
        '<section class="vocaloid-timeline" id="vocaloid" aria-labelledby="vocaloid-title">'
        '<h2 id="vocaloid-title">ボカロ</h2>'
        '<p class="vocaloid-note">歌声合成の曲を発表年順に。ニコニコ初出が先の曲はそちらの年、'
        'CMで先に一部が流れた曲はフル版の公開・配信年で掲載しています。</p>'
        + "".join(groups) + '</section>'
    )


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


def render_playlists(source):
    entries = json.loads((ROOT / "content" / "playlists.json").read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError("プレイリストは配列で指定してください")
    if not entries:
        return ""

    services = {
        "spotify": ("Spotify", r"https://open\.spotify\.com/playlist/[A-Za-z0-9]{22}"),
        "apple": ("Apple Music", r"https://music\.apple\.com/[a-z]{2}/playlist/(?:[^/?#\s]+/)?pl\.[A-Za-z0-9-]+"),
    }
    rows = []
    for entry in entries:
        if not isinstance(entry, dict) or entry.keys() - {"title", "cassette", *services}:
            raise ValueError("プレイリストの項目を確認してください")
        title = entry.get("title")
        cassette = entry.get("cassette")
        if not isinstance(title, str) or not title.strip() or cassette not in (
            "moon", "mint", "jasmine-bremen", "cream-single", "ray", "tsukimi-yachiyo", "itami-kaiba", "iris-out", "nige",
        ):
            raise ValueError("プレイリストの名前とカセットを確認してください")
        links = []
        for key, (label, pattern) in services.items():
            if key not in entry:
                continue
            url = entry[key]
            if not isinstance(url, str) or not re.fullmatch(pattern, url):
                raise ValueError(f"{label}のプレイリストURLを確認してください")
            links.append((label, escape(url)))
        if not links:
            raise ValueError("プレイリストの再生先を指定してください")
        label, url = links[0]
        title = escape(title)
        other_links = "".join(
            f'<a class="playlist-service" href="{service_url}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="{title}を{service}で聴く">{service}で聴く ↗</a>'
            for service, service_url in links[1:]
        )
        rows.append(
            '<li class="playlist-item">'
            f'<a class="playlist-choice" href="{url}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="{title}を{label}で聴く">'
            f'<img class="playlist-cover" src="../assets/cassette-{cassette}.webp" alt="" width="48" height="32">'
            f'<span>{title}</span></a>{other_links}</li>'
        )
    template = (source / "playlist-dialog.html").read_text(encoding="utf-8")
    return template.replace("{{PLAYLIST_ITEMS}}", "\n    ".join(rows))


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
            '<button type="button" class="live-card" data-dialog-trigger aria-haspopup="dialog" aria-controls="live-dialog" aria-label="LIVE 参戦歴はこちら">'
            '<span class="live-portrait"><img src="../assets/live-wristbands-pixel.webp" alt="" width="48" height="46"></span>'
            '<span class="collection-speech" aria-hidden="true">LIVE 参戦歴はこちら</span></button>'
            '<dialog class="collection-dialog" id="live-dialog" aria-labelledby="live-dialog-title">'
            '<div class="collection-dialog-top"><h2 id="live-dialog-title">LIVE 参戦歴</h2>'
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
        for page, entries in shelves.items():
            if not isinstance(entries, list):
                raise ValueError("棚の作品は配列で指定してください")
            for entry in entries:
                if (not isinstance(entry, dict) or entry.keys() - {"title", "creator", "note", "url", "thumbnail", "type", "year", "release", "draft", "poster"}
                        or not isinstance(entry.get("title"), str) or not entry["title"].strip()
                        or not isinstance(entry.get("draft", False), bool)
                        or not all(isinstance(value, str) for key, value in entry.items() if key != "draft")
                        or ("poster" in entry and (page != "films" or entry["poster"] not in FILM_POSTERS))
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
    playlist_dialog = render_playlists(source)
    dialogue_template = (source / "track-dialogue.html").read_text(encoding="utf-8")
    video_portrait = (
        '<div class="track-guide-portrait" data-portrait="tv" hidden>'
        '<img src="../assets/talking-tv.webp" alt="" width="32" height="32"></div>'
    )
    section_preparation = (source / "section-preparation.html").read_text(encoding="utf-8")
    style_revision = sha256((source / "assets" / "style.css").read_bytes()).hexdigest()[:12]
    jukebox_revision = sha256((source / "assets" / "jukebox.js").read_bytes()).hexdigest()[:12]
    dialogue_revision = sha256((source / "assets" / "track-dialogue.js").read_bytes()).hexdigest()[:12]
    collection_dialogs_revision = sha256((source / "assets" / "collection-dialogs.js").read_bytes()).hexdigest()[:12]
    dialogue_script = f'<script defer src="../assets/track-dialogue.js?v={dialogue_revision}"></script>'
    shelf_tabs = tuple(key for key in SHELF_CAPTIONS if key != "favorite")
    shutil.copytree(source / "assets", output / "assets", dirs_exist_ok=True)
    for key, (label, folder) in PAGES.items():
        prefix = "../" if folder else ""
        heading = "最近のお気に入り" if key == "favorite" else label
        scripts = []
        if key == "music":
            scripts.append(f'<script defer src="../assets/jukebox.js?v={jukebox_revision}"></script>')
            scripts.append(f'<script defer src="../assets/collection-dialogs.js?v={collection_dialogs_revision}"></script>')
        if key != "home":
            scripts.append(f'<script defer src="{prefix}assets/now-playing.js?v={now_playing_revision}"></script>')
        if key in SHELF_CAPTIONS:
            scripts.append(dialogue_script)
        if key == "home":
            body = home.replace("{{TIMELINE_CAPTION}}", "ボカロの発表年表")
        elif key in SECTIONS:
            if key == "bonsai":
                contents = render_shelf_links(prefix)
            elif key == "timeline":
                contents = render_vocaloid_timeline(data)
                if SHOW_TIMELINE:
                    contents += render_timeline(data)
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
                .replace("{{PLAYLIST_DIALOG}}", playlist_dialog if key == "music" else "")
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
