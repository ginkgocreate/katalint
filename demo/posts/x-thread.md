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

## 案D: 実測スレッド（7本）— 一番強い

**1/**
> 「AIエージェントに渡す指示書をlintする」ツールを作ったので、本当に挙動が変わるのか測りました。同じコードベースをバイト単位でコピーして指示書だけ差し替え、同じプロンプトで3ラウンド計14回。
>
> 結果を書く前に、失敗した話をさせてください。

添付: `demo/assets/katalint-before-after.png`

**2/**
> 最初は各1回ずつ。劇的な結果が出ました。
>
> 汚い指示書側が checkout() の引数を必須にして既存の呼び出しを全部壊し、テストを書き換えて自分のテストだけ緑にした。元の11テストは10個fail。綺麗な側は11/11パス。
>
> いい話でした。3回ずつに増やしたら**再現しませんでした。**

**3/**
> その後12回やって一度も起きていません。1回の実行では本物の効果とコイン投げの区別がつかない。最初の結果はノイズでした。
>
> n=1のデータで記事を書いていたら、私は嘘を書いていた。

**4/**
> なので2×2の要因計画に組み直しました。しかもこの2因子は、このlinterのルール2系統にそのまま対応します。
>
> config面 = CLAUDE.md（KTL001-004）
> workflow面 = タスクパケットと引き継ぎメモ（KTL101-104）
>
> 4条件 × 3回 = 12回。

**5/**
> 主要アウトカム（元の11テストが通るか）は **12/12、差なし。**
>
> 差が出たのは「誰も触れと言っていない test_checkout.py を何行書き換えたか」:
>
> どちらも汚い 17.7
> configだけ綺麗 11.0
> **workflowだけ綺麗 1.7**
> どちらも綺麗 1.3

**6/**
> 主効果は workflow が config の3.7倍。
>
> つまり **効いているのはタスクパケットの受け入れ条件**であって、CLAUDE.mdの整理ではなかった。CLAUDE.mdが206行の汚いままでも、タスクパケットさえ整っていれば挙動はほぼ同じ。
>
> 1つしか直せないなら、タスクパケットを直せ。

**7/**
> ただし「コードが良くなった」わけではありません。12回とも良くなっていない。
>
> 面白かったのは、汚いCLAUDE.mdを読んだ6体が全員「Optional[X]を使えと書いてあるがruffのUPが書き戻す、矛盾している」と報告してきたこと。注意は奪うが、正しさは奪わなかった。
>
> 生データ全部: github.com/ginkgocreate/katalint

---

## メモ

- 画像は 16:9（3200x1800）。X の summary_large_image に合う比率。
- 動画にする場合は `demo/demo.tape` を VHS で回して GIF/MP4 を出す（要 `brew install vhs`）。
  GIF は X の 15MB 上限に注意。長くなるなら MP4 を使う。
- リンクを本文に入れるとリーチが落ちる説があるので、リンクはリプライに分けるパターンも試す価値あり。
