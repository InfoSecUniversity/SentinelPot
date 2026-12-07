#!/usr/bin/env bash
set -Eeuo pipefail

REPO="$HOME/SentinelPot"
EXPECTED_REMOTE="https://github.com/InfoSecUniversity/SentinelPot.git"

fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
command -v git >/dev/null || fail 'Git is not installed.'
command -v python3 >/dev/null || fail 'Python 3 is not installed.'
[[ -d "$REPO/.git" ]] || fail "Repository not found at $REPO"
cd "$REPO"

REMOTE="$(git remote get-url origin)"
[[ "$REMOTE" == "$EXPECTED_REMOTE" ]] || fail "Unexpected origin: $REMOTE"
[[ -z "$(git status --porcelain)" ]] || fail 'Uncommitted changes found. Review or commit/stash them before updating.'
BRANCH="$(git symbolic-ref --quiet --short HEAD)" || fail 'Detached HEAD. Switch to your normal branch.'
OLD="$(git rev-parse HEAD)"
printf 'Current revision: %s\n' "$OLD"

git fetch --prune origin
NEW="$(git rev-parse "origin/$BRANCH")" || fail "Remote branch origin/$BRANCH not found"
if [[ "$OLD" == "$NEW" ]]; then
  echo 'Already up to date.'
  exit 0
fi
# Only accept updates that are descendants of the current checkout.
git merge-base --is-ancestor "$OLD" "$NEW" || fail 'Remote branch diverged. Manual review required.'
echo 'Incoming changes:'
git log --oneline "$OLD..$NEW"
printf '\nReview changes above. Install this update? [y/N] '
read -r CONFIRM
[[ "$CONFIRM" == 'y' || "$CONFIRM" == 'Y' ]] || { echo 'Cancelled.'; exit 0; }

git merge --ff-only "$NEW"
python3 -m py_compile sentinelpot.py || fail "Syntax check failed. Restore checkout with: git reset --hard $OLD (only if no local changes)."
[[ -f install.sh ]] || fail 'install.sh is missing.'
[[ -f sentinelpot.service ]] || fail 'sentinelpot.service is missing.'
# Installer uses sudo and restarts/enables systemd service.
sudo bash ./install.sh
if systemctl is-active --quiet sentinelpot; then
  echo 'SentinelPot updated and active.'
  sudo systemctl --no-pager --full status sentinelpot | head -n 15 || true
else
  echo 'SentinelPot service is not active. Check: sudo journalctl -u sentinelpot -n 80 --no-pager' >&2
  exit 1
fi
