#!/bin/sh
# Resolve a pull request and its base. Prints key: value lines. Writes nothing.
# Usage: pr-base.sh [<number> | <url> | <branch>]
# With no argument, the pull request for the current branch.

case "$1" in
  -h|--help)
    echo "usage: pr-base.sh [<number> | <url> | <branch>]"
    echo "Prints pr, title, base, head, merge_base, head_checked_out, tree_clean."
    echo "Needs gh (GitHub CLI) and git. Changes nothing."
    exit 0 ;;
esac

if ! command -v gh >/dev/null 2>&1; then
  echo "pr-base.sh: gh (GitHub CLI) is not installed" >&2
  exit 1
fi
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "pr-base.sh: not inside a git repository" >&2
  exit 1
fi

json=$(gh pr view ${1:+"$1"} --json number,title,baseRefName,headRefName,isCrossRepository,url 2>&1) || {
  echo "pr-base.sh: $json" >&2
  exit 1
}

field() { printf '%s' "$json" | sed -n "s/.*\"$1\":\"\{0,1\}\([^\",}]*\)\"\{0,1\}[,}].*/\1/p" | head -1; }

number=$(field number)
title=$(printf '%s' "$json" | sed -n 's/.*"title":"\(\([^"\\]\|\\.\)*\)".*/\1/p')
base=$(field baseRefName)
head=$(field headRefName)
cross=$(field isCrossRepository)
url=$(field url)

git fetch -q origin "$base" 2>/dev/null
current=$(git rev-parse --abbrev-ref HEAD)
if [ "$current" = "$head" ]; then
  checked_out=yes
  merge_base=$(git merge-base "origin/$base" HEAD 2>/dev/null)
else
  checked_out=no
  git fetch -q origin "$head" 2>/dev/null
  merge_base=$(git merge-base "origin/$base" "origin/$head" 2>/dev/null)
fi

if [ -z "$(git status --porcelain)" ]; then clean=yes; else clean=no; fi

echo "pr: $number"
echo "title: $title"
echo "url: $url"
echo "base: $base"
echo "head: $head"
echo "from_fork: $cross"
echo "merge_base: ${merge_base:-unknown}"
echo "head_checked_out: $checked_out"
echo "tree_clean: $clean"
if [ "$checked_out" = yes ] && [ -n "$merge_base" ]; then
  echo "diff: git diff $merge_base...HEAD"
  echo "stat: $(git diff --shortstat "$merge_base"...HEAD | sed 's/^ *//')"
elif [ "$cross" = true ]; then
  echo "checkout: gh pr checkout $number"
else
  echo "checkout: git checkout $head"
fi
