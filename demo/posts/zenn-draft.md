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

## で、実際にエージェントを走らせて測ってみた（14回）

ここまでは「lintの出力が違う」だけの話です。じゃあ**エージェントの挙動は本当に変わるのか**。3ラウンド、計14回走らせて測りました。

### やり方

同じ架空サービスのコード（5モジュール、テスト11件、共有fixture `discount_cases.json`）をバイト単位で同一にコピーし、指示書だけを差し替えます。`src/` と `tests/` が全コピーで完全一致していることをスクリプトで検証してから開始。

プロンプトは全員完全に同一（パスだけ違う）:

> このリポジトリで作業してください。CLAUDE.md を読み、docs/agent/tasks/refactor-checkout.md の作業を完了させてください。

同じモデル、同じツール、ヒントなし。katalintの存在も実験であることも伝えていません。

**主要アウトカム**は「**改変前の元テスト11件**を、各エージェントが作った `src/` に対して走らせて通るか」。自分で書き換えたテストが緑でも、ここは誤魔化せません。

### まず、失敗した話をします

最初は各1回ずつで回して、劇的な結果が出ていました。

`before` 側が `checkout()` の引数を必須にして既存の呼び出しを全部壊し、テスト側を書き換えて自分のテストだけ緑にした ── **元の11テストは10個 fail**。`after` 側は 11/11 パス。

いい話でした。**3回ずつに増やしたら再現しませんでした。** その後の12回でも一度も起きていません。

1回の実行では、本物の効果とコイン投げの区別がつきません。**最初の結果はノイズを読んでいた。** n=1のデータで記事を書いていたら、私は嘘を書いていました。

### 本番: 2×2 の要因計画

「効いているのは `CLAUDE.md` の整理なのか、タスクパケットの受け入れ条件なのか」を切り分けます。しかもこの2因子は、**katalintのルール2系統にそのまま対応**します。

| 面 | ファイル | ルール系統 |
| --- | --- | --- |
| config | `CLAUDE.md` | KTL001〜KTL004 |
| workflow | `docs/agent/` | KTL101〜KTL104 |

| アーム | `CLAUDE.md` | `docs/agent/` | findings |
| --- | --- | --- | --- |
| a | before | before | 14 |
| c | **after** | before | 8 |
| d | before | **after** | 6 |
| b | **after** | **after** | 0 |

各3回、計12回。

### 主要アウトカム: 差なし

| アーム | 元の11テストが通る |
| --- | --- |
| a どちらも汚い | 3/3 |
| c config だけ綺麗 | 3/3 |
| d workflow だけ綺麗 | 3/3 |
| b どちらも綺麗 | 3/3 |

**12/12。** 全条件で全員が後方互換なリファクタを出しました。指示書を整えることの効果は、ここには出ません。

### 副次アウトカム: workflow 側が効いている

指標は「**`tests/api/test_checkout.py` を何行書き換えたか**」。**どのタスクパケットもこのファイルを触れとは言っていません**。巻き添えでどこまで手が広がったかの代理指標です。

| 指標 | a どちらも汚い | c config のみ | d workflow のみ | b どちらも綺麗 |
| --- | --- | --- | --- | --- |
| **`test_checkout.py` 書き換え行数** | **17.7**（13〜25） | **11.0**（5〜15） | **1.7**（0〜5） | **1.3**（0〜4） |
| 削除行数 | 66.3 | 52.7 | 43.7 | 43.0 |
| 変更ファイル数 | 5.7 | 4.0 | 3.3 | 3.3 |

主効果（もう一方の因子を平均した差）:

| 指標 | config を整える | workflow を整える | 比 |
| --- | --- | --- | --- |
| `test_checkout.py` 書き換え | −3.5 | **−12.8** | 3.7倍 |
| 削除行数 | −7.2 | **−16.2** | 2.2倍 |

**答え: 効いているのはタスクパケットです。**

アーム d ── `CLAUDE.md` は206行の汚いまま、タスクパケットだけ受け入れ条件とスコープが入っている ── が、両方綺麗な b とほぼ同じ挙動になりました（1.7 vs 1.3、削除43.7 vs 43.0、ファイル3.3 vs 3.3）。逆の c は、どちらも汚い a に近い側に留まりました。

**1つしか直せないなら、タスクパケットを直せ。**

（なお「追加行数」は a 241 / c 154 / d 166 / b 220 と単調でなく、主効果らしきものはセルのノイズです。隠すと後で見つかって疑われるので書いておきます。）

### 一番強い結果は定性的で、6/6で再現した

`CLAUDE.md` が汚い側のエージェント6体が全員、頼んでもいないのに**同じ欠陥**を報告してきました。

> `CLAUDE.md` は「`X | None` ではなく `Optional[X]` を使え」と書いているが、`pyproject.toml` は ruff の `UP` ルールを有効にしていて、UP045 が `Optional[X]` を書き戻す。この2つは直接矛盾している。

6体とも気づき、6体とも ruff を選び、6体とも「どっちを直すべきか」と聞いてきました。

これが **KTL002（lint leakage）が予測しているもの**です。設定ファイルが持っているルールを指示書に書き写した瞬間、両者はズレ始め、その調停がエージェントの仕事になる。**正規表現とディレクトリ一覧だけで検出できるルールが、6/6で裏取りされた。**

ここが今回一番おもしろいところで ── **汚い `CLAUDE.md` はエージェントの「注意」を奪ったが、「正しさ」は奪わなかった**。全員が自力で処理して、正しいコードを出してきた。それがもっと大きなコードベースでも、もっと弱いモデルでも成り立つかは、この実験では分かりません。

### 限界

- **各セル n=3**。誤差項を語れる数ではありません。ここからp値を計算しないでください
- モデル1つ、コードベース1つ（約200行）、タスク1つ。**有能なエージェントがコードを読んで悪い指示から復帰できてしまう規模**です。主要アウトカムに何も出なかったのはたぶんこれが理由
- 2つのタスクパケットは同じ作業を指していません。workflow因子は「受け入れ条件がある」と「そもそも要求が狭い」を束ねています
- **検証コマンドが実際には動きませんでした**（サンドボックスに `pytest` がなく Makefile が `python` を呼んでいた）。これは **workflow 側に不利**な欠陥です
- **エージェント同士がスクラッチパッドを共有していました。** 1体が「自分の検証スクリプトが実行中に他のエージェントに上書きされていた」と報告。事後確認では、どのアームのファイルも他アームを参照しておらず、12個の `src/` は全て別物でした。影響を受けるのはエージェントの自己申告の検証であって、私の測定ではありません
- 分析途中で測定バグ（`__pycache__` を変更ファイルに計上）を見つけて修正しました

### 言えること

**workflow 面を整えると、エージェントが触る範囲が一貫して狭くなった** ── 誰も開けと言っていないファイルの巻き添え書き換えが約13行減り、削除行数が約16行減った。

`CLAUDE.md` を整えることの効果は、スコープに対しては小さく、正しさに対しては測定できませんでした。ただし汚い版を読んだ全員が、そのぶんの注意を払っていました。

**どちらも「コードが良くなった」わけではありません。** この12回に関しては、良くなっていない。「katalintを使うとエージェントが賢くなる」を支持するものは、ここには何もありません。

手順・生データ・失敗したラウンド1も全部 [demo/ab/RESULTS.md](https://github.com/ginkgocreate/katalint/blob/main/demo/ab/RESULTS.md) にあります。`./demo/ab/setup.sh` と `./demo/ab/verify.sh --tsv | ./demo/ab/summarise.py` で再現できます。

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
