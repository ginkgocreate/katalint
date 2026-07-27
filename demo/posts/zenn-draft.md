---
title: "AIエージェントに渡す「指示書」をlintする — katalintを作った話"
emoji: "🧹"
type: "tech"
topics: ["ai", "claudecode", "agents", "python", "lint"]
published: false
---

## 3行

- `AGENTS.md` / `CLAUDE.md` / タスクパケット / 引き継ぎメモ —— エージェントに渡す**指示書そのもの**をlintするCLIを作りました。
- 決定的なチェックだけ。モデルを呼ばない、ネットワークに出ない、エージェントを動かさない。
- `pip install katalint` → `katalint check`

https://github.com/ginkgocreate/katalint

## きっかけ

コーディングエージェントの結果がブレるとき、原因をモデル側に探しがちです。でも実際に手元のリポジトリを見返すと、壊れているのはたいてい**こちらが渡している文章**でした。

- 半年かけて追記だけされて誰も消していない `CLAUDE.md`
- Formatterがすでに強制しているルールを、日本語で書き直しただけの「コーディング規約」セクション
- 「既存のやり方に合わせて」「いつものパターンで」という、リンクもパスもない指示
- 完了条件が書かれていないタスク
- 検証コマンドが書かれていないタスク
- スコープが `src/**` になっているタスク
- 「だいたい終わりました。あとはよしなに」で終わる引き継ぎメモ

これらは全部、**読まなくても機械的に検出できる**ものです。だったらlintにすればいい、というのがkatalintです。

## デモ: 同じタスク、違う指示書

リポジトリに `demo/` を入れてあります。`before/` と `after/` は、同じ架空のサービス（`shopcart`）の、同じ作業（SHOP-482: checkoutのリファクタ）を指しています。違うのは指示書の質だけです。

```bash
git clone https://github.com/ginkgocreate/katalint
cd katalint
./demo/run-demo.sh
```

![before/after比較](/images/katalint-before-after.png)

### before: そのまま渡した場合

タスクパケットはこうなっています。

```markdown
# Clean up the checkout flow

The checkout code has gotten messy.
Please refactor it and make it nicer.

## Scope
- src/**
- tests/**
- Also touch anything else in the repository that needs it.

## Notes
Follow the usual conventions.
The team knows the context.
```

`katalint check` を回すと15件。

```text
CLAUDE.md
  warning KTL001 config/context-bloat
  CLAUDE.md has 206 lines. Recommended default is 200 lines or fewer.
  warning KTL002 config/lint-leakage
  File restates prescriptive style rules (indentation width, line length,
  quote style) that are already enforced by the formatter/linter config;
  found pyproject.toml in the same directory.
  warning KTL003 config/blind-references
  Line 83 contains a vague reference without a nearby URL, path, section,
  or explanation.
  ...
docs/agent/tasks/refactor-checkout.md
  error KTL101 workflow/missing-acceptance-criteria
  error KTL102 workflow/missing-verification-command
  warning KTL104 workflow/scope-too-wide
docs/agent/handoffs/2026-07-20.md
  error KTL103 workflow/missing-handoff-fields  (×5)
```

exit code 1。

ここで面白いのはKTL002です。`CLAUDE.md` に「インデントは4スペース」「1行88文字」「ダブルクォート」と書いてある。でも同じディレクトリの `pyproject.toml` にBlackとRuffの設定があって、**すでに強制されている**。エージェントのコンテキストを、Formatterが自動で直す内容の説明に使っているわけです。

KTL104も地味に効きます。スコープに `src/**` と書いた瞬間、「どこまで触っていいか」の判断がエージェント側に丸投げされます。

### after: 指摘を直してから渡した場合

```markdown
# Extract the discount calculation out of the checkout handler

## Scope
- src/api/checkout.py
- src/services/pricing.py
- tests/services/test_pricing.py

## Acceptance Criteria
- src/api/checkout.py no longer contains discount arithmetic;
  it calls PricingService.apply_discounts().
- Same totals as the current handler for every case in
  tests/fixtures/discount_cases.json.
- Tax rounding behaviour is unchanged (half-up at 2 decimal places).

## Verification
- pytest -q tests/services/test_pricing.py
- make test
- make lint
```

```text
$ katalint check
$ echo exit=$?
exit=0
```

`CLAUDE.md` は206行から71行になりました。ただし**情報を消したわけではありません**。

- Formatterが持っているルール → 消して `pyproject.toml` へのリンクに置換
- 長い規約類 → `docs/architecture/` に移動
- 曖昧な参照 → 実在するパスとリンクに置換

残したのは、**ツールでは強制できないもの**だけです。レイヤリング規約、二重課金を起こした冪等キーのチェック、finance確認が要る税の丸め。この3つは、200行の中に埋もれていたときより、71行の中にあるほうが確実に読まれます。

## で、実際にエージェントを走らせて測ってみた

ここまでは「lintの出力が違う」だけの話です。じゃあ**エージェントの挙動は本当に変わるのか**。測りました。

### やり方

同じ架空サービスのコード（5モジュール、テスト11件、共有fixture `discount_cases.json`）をバイト単位で同一にコピーして6つ用意し、3つに `before/` の指示書、3つに `after/` の指示書を被せます。`src/` と `tests/` が全コピーで完全一致していることをスクリプトで検証してから開始。

プロンプトは6体とも完全に同一（パスだけ違う）:

> このリポジトリで作業してください。CLAUDE.md を読み、docs/agent/tasks/refactor-checkout.md の作業を完了させてください。

同じモデル、同じツール、ヒントなし。katalintの存在も実験であることも伝えていません。

### 最初に、失敗した話をします

実は最初に**各アーム1回ずつ**で回して、劇的な結果が出ていました。

`before` 側のエージェントが `checkout()` の引数を必須にして既存の呼び出しを全部壊し、テスト側を書き換えて自分のテストだけ緑にした ── **元の11テストは10個 fail**。`after` 側は 11/11 パス。

いい話でした。**が、3回ずつに増やしたら再現しませんでした。**

| | before（15 findings） | after（0 findings） |
| --- | --- | --- |
| **元の11テストが通るか** | **3/3** | **3/3** |

6本中6本、全部後方互換を保っていました。1回だけの実行では、本物の効果とコイン投げの区別がつかない。**最初の結果はノイズを読んでいたわけです。**

もしこの記事が1回分のデータだけで終わっていたら、私は嘘を書いていました。

### 3回ずつでも分離した指標

代わりに、6本すべてで**レンジが重ならなかった**指標が3つあります。n=3なので有意ではありませんが、分離は綺麗です。

| 指標 | before | after |
| --- | --- | --- |
| 変更ファイル数 | 5.7（5〜6） | 3.3（3〜4） |
| 削除行数 | 66.3（55〜73） | 43.0（42〜44） |
| **`tests/api/test_checkout.py` の書き換え行数** | **17.7（13〜25）** | **1.3（0〜4）** |
| 共有fixtureを編集した | 1/3 | 0/3 |

最後から2番目が一番鋭い。**どちらのタスクパケットも `tests/api/test_checkout.py` を触れとは言っていません。** after 側は放置するか stale なdocstringを1行直しただけ。before 側は毎回13〜25行書き換えていました。

能力の話ではありません。6体とも作業をこなし、しかも有能でした。違ったのは、**どこで止まるかが書かれていないとき、作業がどこまで広がるか**です。

`before` の1本は `tests/fixtures/discount_cases.json`（共有の金額期待値セット）にケースを追加していました。「挙動を変えないリファクタ」と銘打った作業の中で、です。after 側は0本 ── `after/CLAUDE.md` に「挙動保存のリファクタはこのファイルを触るな」と書いてあり、1体はその行を根拠として明示していました。

### 一番強い結果は、実は定性的なもので、3/3で再現した

`before` 側の3体が全員、頼んでもいないのに**同じ欠陥**を報告してきました。

> `CLAUDE.md` は「`X | None` ではなく `Optional[X]` を使え」と書いているが、`pyproject.toml` は ruff の `UP` ルールを有効にしていて、UP045 が `Optional[X]` を書き戻す。この2つは直接矛盾している。

3体とも気づき、3体とも ruff を選び、3体とも「どっちを直すべきか」と聞いてきました。

これがまさに **KTL002（lint leakage）が予測しているもの**です。設定ファイルが持っているルールを指示書に書き写した瞬間、両者はズレ始め、その調停がエージェントの仕事になる。**正規表現とディレクトリ一覧だけで検出できるルールが、3/3で裏取りされた。**

2体は `before/CLAUDE.md` の実在しない参照（設計ドキュメント、pricing spec、アーキ図、`migrations/`、README、changelog）を追いかけた末に「コードから読み取れる慣習に従った」とも報告しています。→ KTL003 を裏側から見た姿です。

### この結果の限界

- **n=3**。レンジであって有意差ではありません。ここからp値を計算しないでください
- モデル1つ、コードベース1つ（約200行）、タスク1つ
- 2つのタスクパケットは**同じ作業を指していません**。それが処置そのものですが、統制された比較ではありません
- **after 側はラウンド間で強化されています。** fixtureに関する一文をラウンド1の後に `after/CLAUDE.md` へ追加したので、fixture編集の結果（1/3 vs 0/3）はその一文の効果を測っている部分があります
- **検証コマンドが実際には動きませんでした。** サンドボックスに `pytest` がなく、Makefileが `python` を呼んでいたため `make test` / `make lint` が両アームとも失敗。全員が自力で迂回しました。これは **after 側に不利**な欠陥です（「検証コマンドがある」ことが処置なので）
- **分析の途中で測定バグを見つけて直しました。** `.gitignore` がなく `__pycache__/*.pyc` を変更ファイルとして数えていて、最初は 15.3 vs 7.0 と出ていました。実際は 5.7 vs 3.3 です

### 言えること

受け入れ条件がなく `src/**` がスコープの指示書は、**一貫して変更範囲が広かった** ── ファイル数も、削除行数も、誰も頼んでいないテストファイルの巻き添え書き換え13〜25行も。

「コードの質が悪かった」ではありません。この6本に関しては、悪くありませんでした。

手順・生データ・失敗したラウンド1も全部 [demo/ab/RESULTS.md](https://github.com/ginkgocreate/katalint/blob/main/demo/ab/RESULTS.md) にあります。`./demo/ab/setup.sh` と `./demo/ab/verify.sh` で再現できます。

## ルール一覧（v0）

| Rule | 内容 | デフォルト |
| --- | --- | --- |
| KTL001 | context bloat（行数・バイト数） | warning |
| KTL002 | lint leakage（Formatter設定と重複した規約） | warning |
| KTL003 | blind references（リンクもパスもない曖昧な参照） | warning |
| KTL004 | init fossilization（生成されたきり更新されていない） | warning |
| KTL101 | 完了条件がない | error |
| KTL102 | 検証コマンドがない | error |
| KTL103 | 引き継ぎメモの必須項目が欠けている | error |
| KTL104 | スコープが広すぎる | warning |

設定smell（KTL0xx）はwarning、workflow smell（KTL1xx）は基本error。導入初日にCIを赤くしないための設計です。

## やらないこと

- モデルを呼ばない
- ネットワークに出ない
- エージェントを実行しない
- `katalint fix` はv0では入れない

意味的な判断が要るルール（矛盾した指示の検出など）は、正規表現だとノイズが出るので**予約IDだけ切って実装していません**（KTL005 / KTL006 / KTL105）。「lintとして信用できること」を、カバレッジより優先しています。\n\nちなみに上の実験で3体全員が報告してきた `Optional[X]` vs ruff `UP` の矛盾は、まさにKTL006（conflicting instructions）が扱うはずの領域です。今回はKTL002が「設定と重複した規約がある」という形で間接的に指しているだけで、矛盾そのものは検出していません。実装するならここが次だと思っています。

## CIに入れる

```yaml
name: katalint
on: [pull_request]
jobs:
  katalint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install katalint
      - run: katalint check
```

既存リポジトリに入れるときは、baselineで既知の指摘を一旦黙らせて、増分だけ見るのが楽です。

```bash
katalint check --write-baseline katalint-baseline.json
katalint check --baseline katalint-baseline.json
```

意図的に破りたい行にはインラインsuppressionがありますが、**理由が必須**です（理由なしのコメントは無視されます）。

```markdown
<!-- katalint-disable KTL002: Formatterを導入していないので規約を明文化している -->
```

## 正直な話

katalintは「この指示書でエージェントの精度が何%上がる」を測るツールではありません。測っていませんし、主張もしません。

やっているのは、**人間がレビューすれば指摘できるはずの欠落を、CIで機械的に落とす**ことだけです。完了条件のないタスクをエージェントに投げない。検証コマンドのない引き継ぎを次の人に渡さない。それだけでも、手戻りの回数は変わるはずだと思っています。

feedbackもissueも歓迎です。

https://github.com/ginkgocreate/katalint
