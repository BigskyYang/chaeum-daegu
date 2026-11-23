#!/usr/bin/env bash
# 단계별 codex 검토 실행기.
# 사용: bash scripts/codex_review.sh <단계 폴더명> <회차> <묶음에 넣을 경로...>
#   - reviews/<단계>/prompt.md 를 미리 써 둔다.
#   - 넘긴 경로를 reviews/<단계>/bundle/ 에 복사하고, codex 는 그 폴더 안에서만 읽게 한다(.env 는 넣지 않는다).
#   - 결과: reviews/<단계>/result_r<회차>.md (마지막 줄이 VERDICT: PASS 또는 VERDICT: FAIL)
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
stage="$1"; round="$2"; shift 2
dir="$ROOT/reviews/$stage"
bundle="$dir/bundle"
rm -rf "$bundle"; mkdir -p "$bundle"
cd "$ROOT" || exit 1
for p in "$@"; do
  mkdir -p "$bundle/$(dirname "$p")"
  cp -r "$p" "$bundle/$p"
done
find "$bundle" -name ".env" -delete
cd "$bundle" || exit 1
codex exec -m gpt-6.1-sol -s read-only --skip-git-repo-check \
  -o "$dir/result_r$round.md" - < "$dir/prompt.md" > "$dir/log_r$round.txt" 2>&1
echo "exit=$?"
tail -n 3 "$dir/result_r$round.md" 2>/dev/null
