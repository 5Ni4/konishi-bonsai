# ONGAKU / DOUGA

動画や曲、好きなキャラクターや作家を選んで置いておく、小さな自己紹介サイト。

## 掲載を更新する

`content/picks.json` には公開する作品だけを記入する。項目は `title`、`creator`、`url` と、本人が添えた場合の `note`。YouTubeの `category` は `gaming`、`other`、`music` から指定でき、過去のカテゴリリンクの行き先に使う。動画と曲は同じタイル一覧に表示する。

聴いた曲を掲載する場合は、同じ曲の公式MVを `youtube` の `music` に追加する。公式MVが見つからない場合は、同じ音源のSpotify曲ページを `spotify` に追加する。ジャケット画像を使う場合は、SpotifyのoEmbedが返す `thumbnail_url` を `thumbnail` に記入する。

追加した作品は「ONGAKU / DOUGA」に表示する。本人が「最近のお気に入り」に選んだ作品には `"favorite": true` を付ける。「ONGAKU / DOUGA」から外してお気に入りに残す場合は `"recent": false` を付ける。掲載を変えた日は `updated` を日本時間の日付にする。

本人が選んだキャラクターは `characters`、作家さんは `creators` に追加する。項目は `name` と、必要に応じて公式ページへの `url`、本人のひとことや作品名を添える `note`。「最近のお気に入り」のタイルとして表示する。

`python3 build.py` で公開用HTMLを生成する。レビューを終えた変更を `main` に反映すると GitHub Actions がビルドし、GitHub Pages へ公開する。
