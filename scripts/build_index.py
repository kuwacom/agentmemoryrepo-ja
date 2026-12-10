#!/usr/bin/env python3
"""記憶リポジトリの索引を生成する（Python 標準ライブラリのみ）

対象は「- 本文 [added: ...; source: ...]」形式の箇条書きエントリと [[リンク]] を使う
Markdown リポジトリ。テンプレ固有の分類名には依存しない。

使い方:
  python3 scripts/build_index.py [--root .] [--budget 80] [--dup-threshold 0.9] [--exclude GLOB ...]

出力:
  index/entries.jsonl  1エントリ1行の JSON
  index/summary.md     件数集計・リンク切れ・MEMORY.md 行数・重複候補・形式不備
"""
import argparse
import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

# 索引自身・履歴・VCS は走査しない（index を読むと自己参照で増殖するため）
SKIP_DIRS = {".git", ".venv", "index", "node_modules", "logs", "state"}
ENTRY_RE = re.compile(r"^\s*[-*]\s+(?P<body>.*\[added:\s*(?P<added>[^;\]]*?)\s*;\s*source:\s*(?P<source>[^\]]*?)\s*\]).*$")
META_RE = re.compile(r"\s*\[added:[^\]]*\]")
TAG_RE = re.compile(r"^【(?P<cat>[^·】]+)(?:·(?P<status>[^】]+))?】\s*")
# 状態の区切りは半角中黒「·」(U+00B7) だけを正規とする。全角「・」で書かれたタグは
# 分類名に状態が混ざって黙って「現行」扱いになるので、索引に入れず形式不備に回す
BAD_SEP_TAG_RE = re.compile(r"^【[^】]*・[^】]*】")
LINK_RE = re.compile(r"\[\[([^\[\]|#]+)(?:[|#][^\[\]]*)?\]\]")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# 運用文書・雛形に含まれる書式の例はエントリではないので、既定で索引対象から外す
DEFAULT_EXCLUDE = ["AGENTS.md", "CURATION.md", "README.md", "SETUP-PROMPT.md", "STATUS.md", "_template-*.md"]
# 状態サフィックスが無い場合は現行扱い
DEFAULT_STATUS = "現行"


def iter_markdown(root: Path):
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]):
            continue
        yield path, rel


def strip_non_content(text: str) -> str:
    """コードブロック・インラインコード・HTMLコメント内のリンクは例示なので除外する"""
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"`[^`\n]*`", "", text)


def is_excluded(rel: Path, patterns) -> bool:
    return any(rel.match(p) for p in patterns)


def parse_entries(root: Path, exclude):
    entries = []
    for path, rel in iter_markdown(root):
        if is_excluded(rel, exclude):
            continue
        in_fence = False
        in_comment = False
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if "<!--" in line and "-->" not in line:
                in_comment = True
            if in_comment:
                if "-->" in line:
                    in_comment = False
                continue
            m = ENTRY_RE.match(line)
            if not m or "<!--" in line:
                continue
            body = META_RE.sub("", m.group("body")).strip()
            if BAD_SEP_TAG_RE.match(body):
                continue
            tag = TAG_RE.match(body)
            category = tag.group("cat") if tag else None
            status = (tag.group("status") if tag and tag.group("status") else DEFAULT_STATUS)
            text = TAG_RE.sub("", body).strip()
            added = m.group("added") or "不詳"
            entries.append({
                "file": rel.as_posix(),
                "line": lineno,
                # タグが無い場合はファイル名を分類の代用にする（汎用性のため）
                "category": category or rel.stem,
                "status": status,
                "added": added,
                "added_valid": bool(DATE_RE.match(added)),
                "source": m.group("source") or "",
                "text": text,
                "links": LINK_RE.findall(text),
            })
    return entries


def find_broken_links(root: Path):
    broken = []
    for path, rel in iter_markdown(root):
        content = strip_non_content(path.read_text(encoding="utf-8"))
        for target in sorted(set(LINK_RE.findall(content))):
            t = target.strip()
            # <相手> のようなプレースホルダは書式の例なので検査しない
            if "<" in t or "YYYY" in t:
                continue
            if not any((root / c).is_file() for c in (t, t + ".md")):
                broken.append((rel.as_posix(), t))
    return broken


def normalize(text: str) -> str:
    return re.sub(r"[\s、。,.\-—「」『』（）()]", "", text).lower()


def find_duplicates(entries, threshold: float):
    """同一正規化文は完全一致、それ以外は類似度で候補にする（確定ではなく候補）"""
    pairs = []
    norm = [normalize(e["text"]) for e in entries]
    for i in range(len(entries)):
        for j in range(i + 1, len(entries)):
            a, b = norm[i], norm[j]
            if not a or not b:
                continue
            if a == b:
                ratio = 1.0
            elif abs(len(a) - len(b)) > max(len(a), len(b)) * (1 - threshold):
                continue
            else:
                sm = difflib.SequenceMatcher(None, a, b)
                if sm.real_quick_ratio() < threshold or sm.quick_ratio() < threshold:
                    continue
                ratio = sm.ratio()
            if ratio >= threshold:
                pairs.append((ratio, entries[i], entries[j]))
    return sorted(pairs, key=lambda p: -p[0])


def render_summary(entries, broken, memory_lines, budget, dups, malformed) -> str:
    out = ["# 索引サマリー", "", "<!-- build_index.py が自動生成。手で編集しない -->", ""]
    out += [f"- エントリ総数：{len(entries)}", f"- リンク切れ：{len(broken)}",
            f"- 重複候補：{len(dups)}", f"- 日付不詳・不正：{sum(1 for e in entries if not e['added_valid'])}",
            f"- 形式不備：{len(malformed)}", ""]

    out += ["## MEMORY.md の行数", ""]
    if memory_lines is None:
        out.append("- MEMORY.md が見つからない")
    else:
        mark = "OK" if memory_lines <= budget else "超過"
        out.append(f"- {memory_lines} 行 / 予算 {budget} 行：{mark}")
    out.append("")

    def table(title, counter):
        out.extend([f"## {title}", "", "| 区分 | 件数 |", "|---|---|"])
        out.extend(f"| {k} | {v} |" for k, v in sorted(counter.items()))
        out.append("")

    table("分類別", Counter(e["category"] for e in entries))
    table("状態別", Counter(e["status"] for e in entries))
    table("ファイル別", Counter(e["file"] for e in entries))

    out += ["## リンク切れ", ""]
    out += [f"- `{f}` -> [[{t}]]" for f, t in broken] or ["なし"]
    out += ["", "## 重複候補", ""]
    out += [f"- {r:.2f}：`{a['file']}:{a['line']}` と `{b['file']}:{b['line']}` — {a['text'][:40]}"
            for r, a, b in dups] or ["なし"]
    out += ["", "## 形式不備（メタデータの無い分類タグ付き箇条書き、区切りが「・」の分類タグ。索引には入らない）", ""]
    out += [f"- `{f}:{n}`：{reason}" for f, n, reason in malformed] or ["なし"]
    out.append("")
    return "\n".join(out)


def find_malformed(root: Path, exclude):
    """【タグ】で始まるがメタデータが無い行と、状態の区切りが「・」のタグ。整理の形式点検の材料"""
    res = []
    for path, rel in iter_markdown(root):
        if is_excluded(rel, exclude):
            continue
        in_fence = False
        in_comment = False
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            if in_fence:
                continue
            # 複数行の HTML コメント内の書式例も parse_entries と同じく対象外にする
            if "<!--" in line and "-->" not in line:
                in_comment = True
            if in_comment:
                if "-->" in line:
                    in_comment = False
                continue
            if "<!--" in line:
                continue
            if not re.match(r"^\s*[-*]\s+【", line):
                continue
            if not ENTRY_RE.match(line):
                res.append((rel.as_posix(), n, "メタデータ無し"))
            elif BAD_SEP_TAG_RE.match(re.sub(r"^\s*[-*]\s+", "", line)):
                res.append((rel.as_posix(), n, "区切りが「・」（正規は「·」）"))
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="記憶リポジトリの索引を生成する")
    ap.add_argument("--root", default=".", help="リポジトリのルート")
    ap.add_argument("--budget", type=int, default=80, help="MEMORY.md の行数予算")
    ap.add_argument("--dup-threshold", type=float, default=0.9, help="重複候補の類似度しきい値")
    ap.add_argument("--exclude", nargs="*", default=DEFAULT_EXCLUDE, help="エントリ抽出から外すファイルの glob")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    entries = parse_entries(root, args.exclude)
    broken = find_broken_links(root)
    mem = root / "MEMORY.md"
    memory_lines = len(mem.read_text(encoding="utf-8").splitlines()) if mem.is_file() else None
    dups = find_duplicates(entries, args.dup_threshold)
    malformed = find_malformed(root, args.exclude)

    out_dir = root / "index"
    out_dir.mkdir(exist_ok=True)
    with (out_dir / "entries.jsonl").open("w", encoding="utf-8") as f:
        for i, e in enumerate(entries, 1):
            f.write(json.dumps({"id": i, **e}, ensure_ascii=False) + "\n")
    (out_dir / "summary.md").write_text(
        render_summary(entries, broken, memory_lines, args.budget, dups, malformed), encoding="utf-8")

    print(f"entries={len(entries)} broken_links={len(broken)} duplicates={len(dups)} "
          f"malformed={len(malformed)} memory_lines={memory_lines}/{args.budget}")
    # 異常があっても整理は止めない。終了コードで通知側が拾えるようにする
    problems = bool(broken) or bool(dups) or (memory_lines or 0) > args.budget
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
