#!/usr/bin/env bash
set -euo pipefail

DIR="/srv/ideas/sky-status"
ENV_FILE="/srv/ideas/.deploy.env"
[ -f "$ENV_FILE" ] && set -a && source "$ENV_FILE" && set +a

cd "$DIR"
python3 "$DIR/build_site.py"
rm -rf "$DIR/docs" && cp -a "$DIR/dist" "$DIR/docs" && touch "$DIR/docs/.nojekyll"

# Auto-push to GitHub if git remote 'origin' is configured (triggers free GitHub Pages / Cloudflare Pages rebuild)
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && git remote get-url origin >/dev/null 2>&1; then
  git add dist/ docs/
  if ! git diff --cached --quiet; then
    git commit -m "chore(data): auto-refresh FAA NAS status $(date -u +%Y-%m-%dT%H:%MZ)" >/dev/null
    git push origin main >/dev/null 2>&1 || git push origin HEAD >/dev/null 2>&1 || true
    echo "[$(date -u +%FT%TZ)] Pushed updated SkyStatus site to origin"
  fi
fi
