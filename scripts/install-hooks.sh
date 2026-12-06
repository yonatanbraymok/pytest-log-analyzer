#!/bin/sh
# Tell git to read hooks from the tracked `hooks/` folder instead of `.git/hooks/`.
# Why: `.git/` is never committed, so a hook placed there is lost on every fresh clone.
# This setting is stored in your local .git/config, so each clone must run this once.
set -e
cd "$(git rev-parse --show-toplevel)"
chmod +x hooks/pre-commit   # git silently ignores a hook that is not executable
git config core.hooksPath hooks
echo "Installed: git will now run hooks/pre-commit before every commit."
