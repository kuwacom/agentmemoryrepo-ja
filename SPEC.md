# Agent Memory Repo: フォーマット

リポジトリのレイアウト、エントリ、メタデータ、クロスリンクの仕様です。これは [cognition.com/agent-memory-repo](https://cognition.com/agent-memory-repo#format) の Format セクションをそのまま反映しています。メモリループ、ユースケース、実例は [README](README.md) を参照してください。

## リポジトリのレイアウト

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

## MEMORY.md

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

## エントリとメタデータ

Markdown のノートでは、1つのエントリを1行のバレットで書き、末尾に任意のメタデータを付けます。情報が変わったら、エントリを更新または削除します。

```markdown
- John は請求機能のローンチを調整している [source: https://example.com/sessions/101]
- payments と website は 2026-10-15 のローンチ期限を共有している [source: https://example.com/sessions/102; added: 2026-09-03]
```

メタデータは `[key: value; key: value]` の形式で書きます。キーは自由に追加できます。推奨キーは次のとおりです。

- `source`: その情報を得たエージェントセッションへのリンク。
- `added`: 保存した日付。`YYYY-MM-DD` 形式。

## クロスリンク

ファイル間のリンクには `[[path]]` を使います。パスはメモリのルートから始めます。Markdown ファイルは `.md` を省略し、それ以外のファイルは `[[metrics/autocomplete_keep_rate.sql]]` のように拡張子を残します。情報は1か所にまとめ、他の場所からはリンクで参照してください。ファイルを移動または改名したときは、リンクも更新します。

```markdown
- Priya は請求機能のローンチに向けた価格設定を担当している。[[team_structure]] を参照。
```
