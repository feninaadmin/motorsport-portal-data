# motorsport-portal-data

iOS アプリ「Motorsport Portal」が起動時に読み込む日程データです。
GitHub Pages で公開しています：

https://feninaadmin.github.io/motorsport-portal-data/schedule.json

- ここを更新すると、アプリのアップデートなしで全ユーザーの日程が更新されます。
- 読み込めない時（オフラインなど）は、前回保存したデータか、アプリに入っているデータを使います。
- このデータは各シリーズが公式に発表している日程をもとに、開発者がまとめたものです。

## schedule.json の形式（schemaVersion 1）

| 項目 | 内容 |
|---|---|
| `schemaVersion` | 形式のバージョン。アプリが知らない番号なら読み込まない |
| `updated` | データ更新日（`yyyy-MM-dd`）。アプリの「データ更新日」に表示 |
| `links.privacyPolicy` / `links.contact` | アプリ内のプライバシーポリシー・お問い合わせのリンク先 |
| `seasons[]` | シリーズごとのシーズン（`series` は `F1` / `MotoGP` / `Formula E` / `WEC` / `IndyCar` / `WSBK`。WSBK はアプリの設定でオンにした人だけに表示） |
| `nextSeasonOpeners[]` | 次シーズンの開幕戦（シーズンオフのウィジェット表示用） |
| `wiki.latestYear` | 言語コード → シリーズ → 年。その言語版にまだ記事がない年を出さないための上限（例：`{"it": {"F1": 2026}}`）。1.1 以降 |
| `wiki.pages` | 言語コード → シリーズ → 年 → 記事名。自動で作る記事名が違うときの上書き（例：`{"ja": {"MotoGP": {"2027": "2027年の…"}}}`）。1.1 以降 |
| `circuits` | サーキット名（rounds の circuit と同じ文字列）→ `path`（コース形状。0〜100 の座標の SVG パス、M/L/Z のみ）と `wiki`（`ja`・`en` の記事名。ほかの言語は en の記事名で検索）。1.2 以降 |
| `i18n` | 日本語の文字列 → `{"en": …, "it": …, "es": …}`。アプリに翻訳がない地名・セッション名などを、アプリ更新なしで翻訳する。1.2 以降 |

ラウンド：`label`, `name`, `circuit`, `start` / `end`（開催日 `yyyy-MM-dd`）, `sessions[]`, `cancelled`（省略時 false）, `note`（任意）

セッション：
- `name`：セッション名（日本語。アプリ内で各言語に翻訳）
- `start`：開始時刻（UTC、`yyyy-MM-ddTHH:mmZ`）。`time: false` の時は日付のみ（`yyyy-MM-dd`）
- `time`：false = 時刻未発表（省略時 true）
- `est`：true = 予想時刻（通知しない。省略時 false）
- `class`：下位カテゴリのセッション（`F2` / `F3` / `Moto2` / `Moto3`）。F1・MotoGP のラウンドの中に入れる。アプリの設定でオンにした人だけに表示、ウィジェットには出さない。省略時はメインのセッション

## 互換性の注意
- 1.1 以降のアプリが読む。今後も既存の項目の意味は変えず、項目の追加だけにする（古いアプリは知らない項目を無視する）
- 形式を大きく変える時は `schemaVersion` を上げる（古いアプリはそのデータを読まず、保存済みのデータを使い続ける）

## コース形状の出典
- [bacinger/f1-circuits](https://github.com/bacinger/f1-circuits)（MIT License）
- © OpenStreetMap contributors（[opentrackdata](https://github.com/chendo/opentrackdata) 経由、ODbL）。`circuits` のうち OpenStreetMap 由来の形状は ODbL に従います
- 一部は公開されているコース図をもとに簡略化して描き起こしたもの

## カレンダー（.ics）
`calendar/{シリーズ}-{言語}.ics` は `tools/make_ics.py` が schedule.json から作る購読用カレンダー。
schedule.json を push すると GitHub Actions（.github/workflows/calendar.yml）が自動で作り直す。
手元で作るときは `python3 tools/make_ics.py`。アプリにない名前の翻訳は schedule.json の i18n に足す。
