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

`CLAUDE.md` は206行から68行になりました。ただし**情報を消したわけではありません**。

- Formatterが持っているルール → 消して `pyproject.toml` へのリンクに置換
- 長い規約類 → `docs/architecture/` に移動
- 曖昧な参照 → 実在するパスとリンクに置換

残したのは、**ツールでは強制できないもの**だけです。レイヤリング規約、二重課金を起こした冪等キーのチェック、finance確認が要る税の丸め。この3つは、200行の中に埋もれていたときより、68行の中にあるほうが確実に読まれます。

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

意味的な判断が要るルール（矛盾した指示の検出など）は、正規表現だとノイズが出るので**予約IDだけ切って実装していません**（KTL005 / KTL006 / KTL105）。「lintとして信用できること」を、カバレッジより優先しています。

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
