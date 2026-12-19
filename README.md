# 524の盆栽

動画や曲、好きなキャラクターや作家を選んで置いておく、小さな自己紹介サイト。

## 掲載を更新する

`content/picks.json` には公開する作品だけを記入する。項目は `title`、`creator`、`url` と、本人が添えた場合の `note`。YouTubeの `category` は `gaming`、`other`、`music` から指定できる。`music` とSpotifyの曲は「ONGAKU」、ゲーム実況とその他の動画は「DOUGA」に表示する。

聴いた曲を掲載する場合は、同じ曲の公式MVを `youtube` の `music` に追加する。公式MVが見つからない場合は、同じ音源のSpotify曲ページを `spotify` に追加する。ジャケット画像を使う場合は、SpotifyのoEmbedが返す `thumbnail_url` を `thumbnail` に記入する。

ONGAKUのPICK UPは `content/featured.json` の順に表示する。各項目には曲の `url` と掲示板に出す `label` を記入する。ONGAKUに掲載中の曲が対象で、本人の `note` がある曲はセリフを添える。

本人が「最近のお気に入り」に選んだ作品には `"favorite": true` を付ける。ONGAKU・DOUGAから外してお気に入りに残す場合は `"recent": false` を付ける。掲載を変えた日は `updated` を日本時間の日付にする。

本人が選んだキャラクターは `characters`、作家さんは `creators` に追加する。項目は `name` と、必要に応じて公式ページへの `url`、本人のひとことや作品名を添える `note`。「最近のお気に入り」のタイルとして表示する。

映画などの棚は `content/shelves.json` を編集する。掲載を保留する項目は `"draft": true` を付けると、サイトには表示しない。

`python3 build.py` で公開用HTMLを生成する。`python3 -m http.server 8000 --directory dist` でプレビューを開ける。レビューを終えた変更を `main` に反映すると GitHub Actions がビルドし、GitHub Pages へ公開する。

ドット書体は [DotGothic16](https://github.com/fontworks-fonts/DotGothic16) を使用。ライセンスは [SIL Open Font License](site/assets/dotgothic16-OFL.txt)。

年表の「ボカロ」に掲載する曲は、既存の YouTube 音楽項目に整数の `vocaloid_year` を指定します。後年の転載ではなく楽曲の初出（CM先行の曲はフル版の公開・配信年）を使用します。ニコニコの原投稿で確かめた場合は、任意で `vocaloid_source` にそのURLを追加します。同じ項目から年表とONGAKUを生成するため、曲を二重登録する必要はありません。
