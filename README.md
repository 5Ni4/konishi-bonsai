# コニシの盆栽

動画と曲を選んで置いておく、小さな自己紹介サイト。

## 掲載を更新する

`content/picks.json` には公開する作品だけを記入する。項目は `title`、`creator`、`url` と、本人が添えた場合の `note`。YouTubeでは `category` にゲーム実況の `gaming`、その他の `other`、音楽の `music` を指定する。省略した場合はその他に表示する。

聴いた曲を掲載する場合は、同じ曲の公式MVを `youtube` の `music` に追加する。公式MVが見つからない場合は、同じ音源のSpotify曲ページを `spotify` に追加する。どちらも「音楽」に表示する。

追加した作品は「最近見たもの」に表示する。本人が「最近のお気に入り」に選んだ作品には `"favorite": true` を付ける。「最近見たもの」から外してお気に入りに残す場合は `"recent": false` を付ける。掲載を変えた日は `updated` を日本時間の日付にする。

`python3 build.py` で公開用HTMLを生成する。レビューを終えた変更を `main` に反映すると GitHub Actions がビルドし、GitHub Pages へ公開する。

盆栽のメイン画像は生成画像。
