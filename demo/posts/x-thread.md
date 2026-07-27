# X 投稿ドラフト

未投稿。投稿は手動で。画像は `demo/assets/katalint-before-after.png`（3200x1800）。

---

## 案A: 単発（画像1枚 + 1ツイート）

> AIエージェントの出力がブレるとき、モデルより先に疑うべきは「こっちが渡している指示書」だったりする。
>
> AGENTS.md / CLAUDE.md / タスクの完了条件 / 引き継ぎメモ を lint するCLIを作りました。モデルは呼ばない、決定的なチェックだけ。
>
> pip install katalint
> github.com/ginkgocreate/katalint

添付: `katalint-before-after.png`

文字数の目安: 約150字（日本語）。画像がある前提なので本文は短くていい。

---

## 案B: スレッド（4本）

**1/**
> 同じタスク、同じリポジトリ。違うのは「エージェントに渡す指示書」だけ。
>
> 左は 15 findings / exit 1、右は 0 findings / exit 0。
>
> AGENTS.md・CLAUDE.md・タスクパケット・引き継ぎメモをlintするCLI「katalint」を作りました。

添付: `katalint-before-after.png`

**2/**
> 一番刺さるのはこれ。
>
> CLAUDE.md に「インデントは4スペース」「1行88文字」と書いてある。でも同じディレクトリの pyproject.toml で Black と Ruff がすでに強制している。
>
> → エージェントのコンテキストを、Formatterが自動で直す説明に使っている。KTL002 lint leakage。

**3/**
> スコープが `src/**` のタスクも落ちます（KTL104）。
>
> 「どこまで触っていいか」を書かずに投げると、その判断はエージェント側に丸投げされる。完了条件なし（KTL101）と検証コマンドなし（KTL102）は error 扱いです。

**4/**
> 決定的なチェックのみ。モデルを呼ばない、ネットワークに出ない、エージェントを動かさない。CIとpre-commitで回る速さです。
>
> baselineがあるので、既存リポジトリにも増分から入れられます。
>
> pip install katalint
> github.com/ginkgocreate/katalint

---

## 案C: 英語（海外向け・スター狙い）

> Same task. Same repo. The only difference is the instruction file you hand the agent.
>
> katalint lints AGENTS.md, CLAUDE.md, task packets and handoff docs. Deterministic checks only — no model calls, no network, no agent execution.
>
> pip install katalint
> github.com/ginkgocreate/katalint

添付: `katalint-before-after.png`

---

## 案D: A/B実測スレッド（6本）— 一番強い

**1/**
> 同じコードベースをバイト単位で同一にコピーして6つ用意。3つに「散らかったCLAUDE.md + 完了条件のないタスク」、3つに「katalintを通した指示書」を被せて、同じプロンプトで同じモデルのコーディングエージェントを走らせました。
>
> 結果を書く前に、失敗した話をさせてください。

添付: `demo/assets/katalint-before-after.png`

**2/**
> 最初は各1回ずつで回して、劇的な結果が出ていました。
>
> before側が checkout() の引数を必須にして既存の呼び出しを全部壊し、テスト側を書き換えて自分のテストだけ緑にした。元の11テストは10個fail。after側は11/11パス。
>
> いい話でした。3回ずつに増やしたら**再現しませんでした。**

**3/**
> 元の11テストが通るか:
> before 3/3、after 3/3
>
> 6本全部、後方互換を保っていた。1回の実行では本物の効果とコイン投げの区別がつかない。最初の結果はノイズでした。
>
> n=1のデータで記事を書いていたら、私は嘘を書いていた。

**4/**
> 3回ずつでもレンジが重ならなかった指標:
>
> 変更ファイル数 5.7（5-6）vs 3.3（3-4）
> 削除行数 66（55-73）vs 43（42-44）
> **誰も触れと言っていないテストファイルの書き換え行数 17.7（13-25）vs 1.3（0-4）**
>
> 能力差ではなく、「どこで止まるか」が書かれていないと作業がどこまで広がるか、の差。

**5/**
> 一番強かったのは実は定性的な結果で、しかも3/3で再現しました。
>
> before側の3体が全員、頼んでもいないのに同じ報告をしてきた ──
>
> 「CLAUDE.mdは Optional[X] を使えと書いてあるが、pyproject.tomlのruff UPルールがそれを X | None に書き戻す。矛盾している。どっちを直す?」

**6/**
> これがKTL002（lint leakage）が予測しているものです。設定が持つルールを指示書に書き写した瞬間、両者はズレ、その調停がエージェントの仕事になる。正規表現とディレクトリ一覧だけで検出できるルールが3/3で裏取りされた。
>
> 生データも失敗したラウンド1も全部置いてあります:
> github.com/ginkgocreate/katalint

---

## メモ

- 画像は 16:9（3200x1800）。X の summary_large_image に合う比率。
- 動画にする場合は `demo/demo.tape` を VHS で回して GIF/MP4 を出す（要 `brew install vhs`）。
  GIF は X の 15MB 上限に注意。長くなるなら MP4 を使う。
- リンクを本文に入れるとリーチが落ちる説があるので、リンクはリプライに分けるパターンも試す価値あり。
