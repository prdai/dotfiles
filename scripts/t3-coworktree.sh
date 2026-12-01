#!/usr/bin/env bash
# T3 Code worktreeLayout command that makes thread checkouts with git-coworktree
# (copy-on-write clones on btrfs/XFS/APFS). Wire it into a repo's t3.json:
#
#   "worktreeLayout": {
#     "create": "~/.dotfiles/scripts/t3-coworktree.sh create",
#     "remove": "~/.dotfiles/scripts/t3-coworktree.sh remove"
#   }
#
# Reflink cannot cross filesystems. When T3's worktree folder is on a disk that
# cannot clone from the repo, the checkout goes under T3_COWORKTREE_DIR (default
# ~/.t3/coworktrees) and T3's folder becomes a symlink to it. When neither place
# can clone, it is a plain git worktree in T3's folder.
set -euo pipefail

: "${T3_PROJECT_ROOT:?run by T3 Code with T3_PROJECT_ROOT set}"
: "${T3_WORKTREE_PROJECT_PATH:?run by T3 Code with T3_WORKTREE_PROJECT_PATH set}"
: "${T3_WORKTREE_BRANCH:?run by T3 Code with T3_WORKTREE_BRANCH set}"

cow_dir="${T3_COWORKTREE_DIR:-$HOME/.t3/coworktrees}"
target="$T3_WORKTREE_PROJECT_PATH"
branch="$T3_WORKTREE_BRANCH"
base="${T3_WORKTREE_BASE:-}"

repo_git() { git -C "$T3_PROJECT_ROOT" "$@"; }

worktree_cmd() {
  if command -v git-coworktree >/dev/null; then
    echo coworktree
    return
  fi
  echo "t3-coworktree: git-coworktree not on PATH, using git worktree" >&2
  echo worktree
}

can_reflink_into() {
  local dir="$1" probe
  mkdir -p "$dir"
  probe="$(mktemp -p "$dir" .reflink-probe.XXXXXX)"
  local ok=0
  cp --reflink=always "$(repo_git rev-parse --absolute-git-dir)/HEAD" "$probe" 2>/dev/null || ok=1
  rm -f "$probe"
  return "$ok"
}

checkout_dir() {
  local parent
  parent="$(dirname "$target")"
  if can_reflink_into "$parent" || ! can_reflink_into "$cow_dir"; then
    echo "$target"
    return
  fi
  echo "$cow_dir/$(basename "$T3_PROJECT_ROOT")/$(basename "$target")"
}

add_worktree() {
  local dir="$1" cmd
  cmd="$(worktree_cmd)"
  repo_git worktree prune
  if repo_git show-ref --verify --quiet "refs/heads/$branch"; then
    repo_git "$cmd" add "$dir" "$branch"
    return
  fi
  repo_git "$cmd" add -b "$branch" "$dir" ${base:+"$base"}
}

# T3 pre-creates the thread folder empty; replace it with a link to the real checkout.
link_target() {
  local dir="$1"
  [ "$dir" = "$target" ] && return
  rmdir "$target" 2>/dev/null || true
  ln -sfn "$dir" "$target"
}

create() {
  local dir
  dir="$(checkout_dir)"
  # T3 reruns create when the thread folder goes missing; reuse a surviving checkout.
  if [ "$dir" != "$target" ] && [ -e "$dir/.git" ]; then
    link_target "$dir"
    return
  fi
  mkdir -p "$(dirname "$dir")"
  add_worktree "$dir"
  link_target "$dir"
}

# Only symlinked checkouts need work here; T3 removes in-place checkouts itself.
remove() {
  [ -L "$target" ] || return 0
  local dir
  dir="$(readlink "$target")"
  if [ -e "$dir" ]; then
    repo_git worktree remove --force "$dir"
  fi
  rm -f "$target"
  repo_git worktree prune
}

case "${1:-}" in
  create) create ;;
  remove) remove ;;
  *)
    echo "usage: t3-coworktree.sh create|remove" >&2
    exit 2
    ;;
esac
