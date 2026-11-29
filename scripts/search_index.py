#!/usr/bin/env python3
"""index/entries.jsonl をキーワードで AND 検索する（Python 標準ライブラリのみ）

使い方:
  python3 scripts/search_index.py 山田 見積 [--root .] [--category 案件] [--status 現行]

既定では全状態を対象にする。現行のみに絞るなら --status 現行。
"""
import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description="索引をキーワードで AND 検索する")
    ap.add_argument("keywords", nargs="+", help="全てを含むエントリだけ返す（大文字小文字は区別しない）")
    ap.add_argument("--root", default=".", help="リポジトリのルート")
    ap.add_argument("--category", help="分類で絞る")
    ap.add_argument("--status", help="状態で絞る（例：現行、案件の完結なら 完結）")
    args = ap.parse_args()

    path = Path(args.root).resolve() / "index" / "entries.jsonl"
    if not path.is_file():
        print("index/entries.jsonl が無い。先に scripts/build_index.py を実行する", file=sys.stderr)
        return 2

    words = [w.lower() for w in args.keywords]
    hits = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        if args.category and e["category"] != args.category:
            continue
        if args.status and e["status"] != args.status:
            continue
        # 本文だけでなく出典・分類も検索対象にして、相手名や出典での絞り込みを可能にする
        haystack = " ".join([e["text"], e["source"], e["category"], e["status"]]).lower()
        if all(w in haystack for w in words):
            hits += 1
            print(f"- [{e['category']}/{e['status']}] {e['text']}")
            print(f"  出典ファイル: {e['file']}:{e['line']}  added: {e['added']}  source: {e['source']}")
    print(f"{hits} 件", file=sys.stderr)
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
