# Agent Memory Repo

エージェントは、セッションをまたいで物事を覚えていると、より良く働きます。Agent Memory Repo を使うと、エージェントはあなたから学んだことをリアルタイムに保存し、そのメモリはセッションをまたいで常に最新の状態になります。メモリ同士はリンクでつながっているので、エージェントは wiki のようにたどって参照できます。

仕様は [cognition.com/agent-memory-repo](https://cognition.com/agent-memory-repo) でも公開されています。

## エージェントで試す

### 次のセッションにメモリを持たせる

試用用の好みを保存し、新しいセッションでそれを尋ねます。メモリは別のリポジトリに置かれ、公開されている仕様リポジトリには置かれません。

このローカルでの試用には、永続的なストレージがある同じマシンを使ってください。クラウドセッションや別のマシンでセッションをまたいでメモリを引き継ぐには、非公開のリモートまたは他の永続ストレージが必要です。

### 1. スキルをインストールする

**Devin CLI。** ターミナルで次のコマンドを実行し、新しい Devin セッションを開始します。（[インストールガイド](https://docs.devin.ai/cli/extensibility/plugins/overview)）

```sh
devin plugins install AgentMemoryRepo/agentmemoryrepo
```

**Claude Code、Cursor などその他。** プロジェクトで次のコマンドを実行し、インストーラーで使用するエージェントを選びます。Node.js と Git が必要です。必要に応じてエージェントを再起動してください。（[インストールガイド](https://github.com/vercel-labs/skills#install-a-skill)）

```sh
npx skills add AgentMemoryRepo/agentmemoryrepo --skill agent-memory-repo
```

### 2. メモリを保存する

次の文をエージェントに送ります。エージェントはリポジトリを作成し、エントリを保存して commit します。

最初のセッション:

```text
agent-memory-repo スキルを使って、この試用のために別のローカルメモリリポジトリをセットアップしてください。次の試用用の好みを保存してください: 簡潔な箇条書きの要約を好む。リモートは設定しないでください。次のセッションで再利用できるよう、メモリリポジトリのフルパスを教えてください。
```

### 3. 新しいセッションを始める

同じプロジェクトと同じマシンを使い、プレースホルダーをエージェントから教えられたパスに置き換えます。新しいセッションでは、リポジトリから保存した好みを取り出せるはずです。

次のセッション:

```text
agent-memory-repo スキルを使い、<前のセッションで教えられたフルパスを貼り付け> にあるメモリリポジトリを参照してください。試用用に保存した好みは何でしたか？
```

メモリリポジトリはローカルのままで、この試用ではリモートは設定されません。メモリを使いたいときにスキルを呼び出してください。自動起動と定期的な Dreaming は含まれません。

## メモリループ

どのセッションも同じ手順で進みます。

1. 最新のメモリを **Clone** する。
2. タスクに必要なものを **Grep** で探す、またはリンクをたどる。
3. エージェントが学んだことに合わせてエントリを **Update** する。人間の介在は不要。
4. 編集のたびに **Push** する。

## Dreaming

Dreaming は、定期的に実行される専用のエージェントです。役割は2つあります。

- **新しいメモリを追加する。** セッションをまたいだパターンを見つけ、新しいエントリとして保存します。
- **メモリを整理する。** 重複を統合し、古いエントリを削除し、情報源を確認して矛盾を解消します。

## ユースケース

**個人のメモリ。** 誰と働いているか、プロジェクトがどうつながっているかなど、ユーザーのコンテキストをセッションをまたいで覚えておきます。どのセッションも同じメモリリポジトリを読み、更新します。

**エージェント群（swarm）。** 並列で動くエージェント間で発見を共有します。各エージェントは同じメモリリポジトリに push し、衝突する編集は git が検出します。

**チームのメモリ。** 顧客、プロセス、ツールに関する知識を共有します。特にコードリポジトリを持たないチームに向いています。あるメンバーがサポート調査で得た教訓が、全員のエージェントで使えるようになります。

**マルチプレイヤー。** メモリはフォルダなので組み合わせられます。新しいユーザーがセッションに参加したら、そのユーザーのメモリリポジトリを同じマシンに clone できます。

## フォーマット

リポジトリのレイアウト、エントリ、メタデータ、クロスリンクの仕様です。このフォーマットは [SPEC.md](SPEC.md) にもあります。

### リポジトリのレイアウト

ファイルやフォルダは自由に構成できます。リポジトリには Markdown のノート、SQL クエリ、スクリプトなどを置けます。

```text
memory-john/
  MEMORY.md
  team_structure.md
  using_datadog_mcp.md
  projects/
    payments.md
    website.md
  metrics/
    autocomplete_keep_rate.sql
```

### MEMORY.md

`MEMORY.md` はリポジトリの入口です。エージェントは毎回のセッション開始時にこれを読み込むので、短く保ってください。すべてのセッションに必要な内容だけを書き、それ以外は他のファイルへのリンクにします。

`MEMORY.md`:

```markdown
# Memory: John

- John はプロダクトチームを率いている [source: https://example.com/sessions/100]

## Index
- [[team_structure]]
- [[projects/payments]]
- [[projects/website]]
```

### エントリとメタデータ

Markdown のノートでは、1つのエントリを1行のバレットで書き、末尾に任意のメタデータを付けます。情報が変わったら、エントリを更新または削除します。

```markdown
- John は請求機能のローンチを調整している [source: https://example.com/sessions/101]
- payments と website は 2026-10-15 のローンチ期限を共有している [source: https://example.com/sessions/102; added: 2026-09-03]
```

メタデータは `[key: value; key: value]` の形式で書きます。キーは自由に追加できます。推奨キーは次のとおりです。

- `source`: その情報を得たエージェントセッションへのリンク。
- `added`: 保存した日付。`YYYY-MM-DD` 形式。

### クロスリンク

ファイル間のリンクには `[[path]]` を使います。パスはメモリのルートから始めます。Markdown ファイルは `.md` を省略し、それ以外のファイルは `[[metrics/autocomplete_keep_rate.sql]]` のように拡張子を残します。情報は1か所にまとめ、他の場所からはリンクで参照してください。ファイルを移動または改名したときは、リンクも更新します。

```markdown
- Priya は請求機能のローンチに向けた価格設定を担当している。[[team_structure]] を参照。
```

## 組み合わせ可能性（Composability）

1つのセッションで複数のメモリリポジトリを同時に読み込めます。たとえば、Alice が自分のメモリでセッションを開始します。Bob が参加すると、エージェントは Bob のメモリを同じマシンに clone します。

```text
1. Alice がセッションを開始

vm/
└── memory-alice/        ← セッション開始時に clone
    ├── MEMORY.md
    └── …

2. Bob がセッションに参加

vm/
├── memory-alice/
│   ├── MEMORY.md
│   └── …
└── memory-bob/          ← Bob の参加時に clone
    ├── MEMORY.md
    └── …
```

Bob のリポジトリがマシンに入ると、エージェントは両方の `MEMORY.md` を読み、必要に応じてリンクをたどります。Bob のメモリが clone されるのは、Bob がセッションと共有することを選んだ場合だけです。

リポジトリは別々のままです。エージェントは誰が何を言ったかを把握し、それぞれのメモリを正しいリポジトリに書き込みます。Alice の好みは `memory-alice/` に、Bob の好みは `memory-bob/` に入ります。書き込み先が不明なときは、エージェントが質問します。

各リポジトリは自身の所有権、権限、履歴を保つので、今後のセッションではそれらを自由な組み合わせで使えます。

<details>
<summary><strong>例: 保存した SQL クエリを再利用する</strong></summary>

John が「先週のリリースでオートコンプリートに悪影響はあった？」と尋ねたとします。

これは新しいセッションです。エージェントには John とのチャット履歴がありません。まず `MEMORY.md` を読み、次のエントリを見つけます。

`MEMORY.md`:

```markdown
- オートコンプリートは、コードとイベントでは ghost_text と呼ばれている。イベントを "autocomplete" で検索しても何も出ない。[[metrics/autocomplete_keep_rate.sql]] は、表示された提案のうち、ユーザーが受け入れて30秒間保持した割合を返す。これがチームでこの機能を測る方法である [source: https://example.com/sessions/105]
```

エージェントはリンクをたどって保存済みのクエリを開きます。

`metrics/autocomplete_keep_rate.sql`:

```sql
SELECT date(created_at) AS day,
  COUNT(*) FILTER (WHERE name = 'ghost_text_kept') * 1.0
  / COUNT(*) FILTER (WHERE name = 'ghost_text_shown')
    AS keep_rate
FROM events
WHERE name IN ('ghost_text_shown', 'ghost_text_kept')
  AND created_at > now() - interval '30 days'
GROUP BY day
ORDER BY day;
```

エージェントはこれを実行し、John に答えます。リリース当日に維持率が 31% から 24% に下がりました。John は、この機能がコード上で何と呼ばれているかも、チームがどう測っているかも説明していません。

1週間前は、もっと大変でした。John がオートコンプリートの調子を尋ねると、エージェントは誰も使っていないと報告しました。John はエディタのコードにある `ghost_text` を教えなければなりませんでした。次の回答では、表示された提案をすべて数えたため、John は、チームはユーザーが保持したものだけを数えると説明する必要がありました。エージェントは学んだことを保存しました。

今回、John が尋ねたのは1回だけです。

</details>

<details>
<summary><strong>例: swarm が遅いチェックアウトを解決する</strong></summary>

チェックアウトはほとんどのユーザーにとって速く、リクエストの中央値は 80 ms です。しかし 100 リクエストに 1 回は 2.4 秒かかり、理由は誰にもわかりません。John はエージェントに原因の調査を頼みます。エージェントは4つのエージェントを起動し、データベース、ランタイム、キャッシュ、ロードバランサーを1つずつ担当させます。最初に、John のメモリリポジトリに swarm 用のフォルダを作ります。

```text
memory-john/
  MEMORY.md
  team_structure.md
  projects/
    payments.md
    website.md
  swarms/
    slow-checkout/         ← swarm ごとに1フォルダ
      README.md            ← 目標とルール
      findings.md          ← 各エージェントが測定したこと
      questions.md         ← エージェント同士の質問
      agents/
        database.md        ← エージェントごとに1つのノート
        runtime.md
        cache.md
        load_balancer.md
      scripts/
        bench.sh           ← 全エージェントが実行する唯一のベンチマーク
```

`README.md` は、各エージェントにフォルダの使い方を伝えます。

`swarms/slow-checkout/README.md`:

```markdown
# Swarm: なぜチェックアウトは 100 リクエストに 1 回遅いのか？

- 中央値は 80 ms。最も遅い 1% は 2.4 秒かかる。目標は 500 ms 未満 [source: https://example.com/sessions/300]
- 数値を比較できるよう、測定は [[swarms/slow-checkout/scripts/bench.sh]] だけで行う
- 各ステップの前に、pull して findings と questions を読む
- 測定したことは、除外したことも含めて findings に書く
- 他のエージェントの担当範囲が自分の観測を説明しうる場合は、questions で質問する
```

各エージェントはリポジトリを clone し、自分の担当範囲を調べます。1時間後、`findings.md` には3つの事実が並びます。どれも問題を説明できていません。

`swarms/slow-checkout/findings.md`:

```markdown
- Database: クエリは速い。ただしバースト時には、空き接続を待つリクエストが最大 2 秒待たされる [source: https://example.com/sessions/301]
- Runtime: ガベージコレクションにより、サーバーが約 400 ms、10 秒に 1 回停止する [source: https://example.com/sessions/302]
- Load balancer: 除外。迂回しても遅いリクエストは遅いまま [source: https://example.com/sessions/303]
```

ランタイムのエージェントは、なぜ 10 秒周期でメモリが埋まるのかがわかりません。そこで swarm に質問します。データベースのエージェントも同様です。

`swarms/slow-checkout/questions.md`:

```markdown
- Runtime の質問: 10 秒ごとに実行されて大量のメモリを使う処理はあるか？ [source: https://example.com/sessions/302]
  - Cache の回答: ある。価格キャッシュの更新が 10 秒ごとに走り、価格テーブル全体（約 2 GB）を再構築する [source: https://example.com/sessions/304]
- Database の質問: 停止は正確にはいつ起きているか？ 自分のバーストも 10 秒間隔になっている [source: https://example.com/sessions/301]
  - Runtime の回答: 毎分の :03、:13、:23 秒。あなたのバーストはそのたびに 50 ms 以内で始まっている [source: https://example.com/sessions/302]
```

これで3つの事実がつながり、データベースのエージェントが原因を書きます。

`swarms/slow-checkout/findings.md`:

```markdown
- 原因: 価格キャッシュの更新が 10 秒ごとに 2 GB のテーブルを再構築する。これが 400 ms の停止を引き起こす。停止中にリクエストが溜まり、その後一斉にデータベース接続を要求して、20 本のプールが枯渇する [source: https://example.com/sessions/301] [source: https://example.com/sessions/302] [source: https://example.com/sessions/304]
- 修正: 変更された価格だけを更新する。最も遅い 1% は、bench.sh で 2.4 秒から 310 ms に下がる [source: https://example.com/sessions/304]
```

単独で原因を見つけられたエージェントはいませんでした。キャッシュのエージェントは、自分の更新処理に問題を見つけられませんでした。データベースのエージェントは、原因不明の待ちを見ていました。ランタイムのエージェントは、発生源不明の停止を見ていました。

4つのエージェントは、この間ずっと同じ2つのファイルに書き込んでいます。git はほとんどの commit をマージします。2つのエージェントが同じ行を編集した場合は、git が後からの push を拒否し、そのエージェントは両方のバージョンを読んでから1つを書きます。

swarm が終わると、最初のエージェントが `MEMORY.md` のインデックスに1行を追加します。

`MEMORY.md`:

```markdown
## Index
- [[team_structure]]
- [[projects/payments]]
- [[projects/website]]
- [[swarms/slow-checkout/README]]
```

フォルダはリポジトリに残ります。後で John が検索の遅さについて尋ねたとき、そのセッションはリンクをたどり、`bench.sh` を再利用して、まず停止が起きていないかを確認します。

</details>

## オープンな開発

Agent Memory Repo はもともと Cognition が開発し、オープンスタンダードとして公開されました。より広いエコシステムからの貢献を歓迎します。

変更の提案や議論の確認は、[GitHub リポジトリ](https://github.com/AgentMemoryRepo/agentmemoryrepo)で行えます。

## ライセンス

[MIT](LICENSE)
