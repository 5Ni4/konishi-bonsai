# コニシの盆栽

動画と曲を選んで置いておく、小さな自己紹介サイト。

## 掲載を更新する

`content/picks.json` には公開する作品だけを記入する。項目は `title`、`creator`、`url` と、本人が添えた場合の `note`。掲載を差し替えた日は `updated` を日本時間の日付にする。

`python3 build.py` で公開用HTMLを生成する。レビューを終えた変更を `main` に反映すると GitHub Actions がビルドし、GitHub Pages へ公開する。

盆栽のメイン画像は生成画像。
