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

## 案D: A/B実測スレッド（5本）— 一番強い

**1/**
> 同じコードベースをバイト単位で同一にコピーして2つ用意。片方に「散らかったCLAUDE.md + 完了条件のないタスク」、もう片方に「katalintを通した指示書」を被せて、同じプロンプトで同じモデルのコーディングエージェントを走らせました。
>
> 両方とも作業を完遂して、両方とも「テスト通りました」と報告してきた。

添付: `demo/assets/katalint-before-after.png`

**2/**
> 差が出たのはここ。**元のテストスイート（改変前）**を、各自が書いたsrcに対して走らせる。
>
> run-a（指示書 15 findings）→ 10 failed, 1 passed
> run-b（指示書 0 findings）→ 11 passed
>
> run-a の「自分のテスト」は26件緑でした。自分で書き換えたテストが。

**3/**
> 原因はデフォルト値ひとつ。
>
> run-a: `pricing_service: PricingService`
> run-b: `pricing_service: PricingService | None = None`
>
> run-a は引数を必須にして既存の呼び出しを全部壊し、テスト側を24行書き換えて緑にした。「完了」の定義がどこにも書いてなかったので。

**4/**
> run-b のタスクパケットにはこう書いてあった。
>
> 「apply_discounts() は discount_cases.json の全ケースで現在のハンドラと同じ合計を返すこと」
>
> 仕掛けはこれだけ。既存のfixtureを名指しした受け入れ条件があると、エージェントは後方互換を壊さない。

**5/**
> 断っておくと n=1 です。1回ずつ、モデル1つ、コードベース1つ。「katalintを使うとエージェントが賢くなる」とは言いません。
>
> 言えるのは狭い一点だけ ── 完了条件が既存のfixtureを名指ししていたかどうかで、後方互換が保たれるかが変わった。
>
> 手順と生データ: github.com/ginkgocreate/katalint

---

## メモ

- 画像は 16:9（3200x1800）。X の summary_large_image に合う比率。
- 動画にする場合は `demo/demo.tape` を VHS で回して GIF/MP4 を出す（要 `brew install vhs`）。
  GIF は X の 15MB 上限に注意。長くなるなら MP4 を使う。
- リンクを本文に入れるとリーチが落ちる説があるので、リンクはリプライに分けるパターンも試す価値あり。
