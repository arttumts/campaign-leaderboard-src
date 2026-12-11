#!/usr/bin/env bash
# Pushes the built site (_site/) to the public site repo, which GitHub Pages serves.
# The source repo can then be private. Only the latest version is kept there (one commit, force-pushed),
# so the public repo stays small however often the data changes.
#
#   SITE_DEPLOY_KEY  secret: private SSH key whose public half is a deploy key (with write access) on the site repo
#   SITE_REPO        owner/name of the site repo (default arttumts/campaign-leaderboard)
# Without the key, nothing is pushed and "published=false" tells the workflow to use GitHub Pages directly.
set -euo pipefail
SITE_REPO="${SITE_REPO:-arttumts/campaign-leaderboard}"
if [ -z "${SITE_DEPLOY_KEY:-}" ]; then
  echo "No SITE_DEPLOY_KEY: deploying with GitHub Pages from this repo."
  echo "published=false" >> "$GITHUB_OUTPUT"; exit 0
fi
if [ "$SITE_REPO" = "$GITHUB_REPOSITORY" ]; then      # never overwrite the source repo itself
  echo "SITE_REPO is this repo; rename the source repo first. Deploying with GitHub Pages instead."
  echo "published=false" >> "$GITHUB_OUTPUT"; exit 0
fi
mkdir -p ~/.ssh
printf '%s\n' "$SITE_DEPLOY_KEY" > ~/.ssh/site_key; chmod 600 ~/.ssh/site_key
ssh-keyscan -t ed25519 github.com >> ~/.ssh/known_hosts 2>/dev/null
export GIT_SSH_COMMAND="ssh -i ~/.ssh/site_key -o IdentitiesOnly=yes"
cd _site
touch .nojekyll                                       # serve files as they are (no Jekyll build)
git init -q -b main
git config user.name "campaign-points bot"; git config user.email "actions@users.noreply.github.com"
git add -A
git commit -q -m "Site update $(date -u +%Y-%m-%dT%H:%MZ)"
git push -q --force "git@github.com:${SITE_REPO}.git" main
rm -f ~/.ssh/site_key
echo "Published to https://github.com/${SITE_REPO}"
echo "published=true" >> "$GITHUB_OUTPUT"
