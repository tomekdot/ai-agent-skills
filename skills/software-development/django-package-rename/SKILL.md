---
name: django-package-rename
description: Rename a Django project package/module (or any code identifier) across the whole repo while preserving git history and keeping the app runnable. Covers the safe git mv + grep/sed flow, the Windows PYTHONPATH gotcha for verification, version tagging for rollback, and recovery from a corrupted index.
version: 1.0.0
author: tomekdot
tags: [git, django, rename, refactor, migration, rebrand]
---

# Django Package / Code Identifier Rename

## What
Rename a Django **project package** (the `startproject` module, e.g.
`music_tracker` → `aware_loc`) or any code identifier that appears in many
files, across the entire repo — without breaking imports, deploy config, or
git history.

This is a DIFFERENT task from rewriting **commit messages** (that is the
`rename-git-commits` skill). Here we touch *code and config files*, not the
git log.

## When to use
- REBRAND-PKG tasks (product rename: package no longer matches the product name).
- Consolidating / splitting a Django project module.
- Any "rename this symbol everywhere" refactor where the name appears in
  imports, settings, wsgi/asgi, celery, Procfile, render yaml, setup.py, docs.

## Decision: package vs app label
- **Rename the project package** (`music_tracker/`) — safe-ish: only import
  paths change. DB schema is unaffected because the *app labels* (`tracker`,
  `recommender`) stay the same.
- **Do NOT rename Django app labels** (`tracker/` → `something/`) unless you
  mean it: that changes `INSTALLED_APPS`, every `ForeignKey`/migration
  reference, and requires a DB migration + `makemigrations --name`. Scope that
  as its own task.

## How (the working recipe)

```bash
cd /repo
# 1. Rename the package dir. git records it as a rename (history preserved).
git mv music_tracker aware_loc

# 2. Replace the identifier everywhere EXCEPT venv/staticfiles.
git grep -l "music_tracker" -- ':(exclude)venv' ':(exclude)staticfiles' \
  | xargs sed -i 's/music_tracker/aware_loc/g'

# 3. Also fix the PyPI/dist name if setup.py uses it (e.g. django-music-tracker).
sed -i 's/django-music-tracker/aware-loc/g' setup.py

# 4. Verify it still loads (Django system check is read-only, no DB needed).
export PYTHONPATH=                       # Windows: hermes-agent venv shadows project venv
source venv/Scripts/activate             # Linux/macOS: source venv/bin/activate
python manage.py check                   # expect: "System check identified no issues (0 silenced)"

# 5. Tag for rollback, then commit + push.
git tag -a v0.2.0 -m "aware_loc package rename — current stable"
git add -A && git commit -m "Feature: Rename project package music_tracker -> aware_loc"
git push origin main && git push origin v0.2.0
```

### What to change (checklist)
- `manage.py` → `DJANGO_SETTINGS_MODULE='aware_loc.settings'`
- `aware_loc/settings.py` → `ROOT_URLCONF='aware_loc.urls'`, `WSGI_APPLICATION='aware_loc.wsgi.application'`
- `aware_loc/wsgi.py`, `asgi.py` → `DJANGO_SETTINGS_MODULE`
- `aware_loc/celery.py` → `os.environ.setdefault(...)` AND `app = Celery('aware_loc')`
- `Procfile`, `render.yaml`, `render-simple.yaml` → `gunicorn aware_loc.wsgi:application`, `celery -A aware_loc`
- `scripts/*.py`/`.bat` that set `DJANGO_SETTINGS_MODULE` or call `celery -A music_tracker`
- README / CONTRIBUTING / SECURITY / TODO references to the old folder name

## Pitfalls (HARD-WON — hit in the 2026-07 awaredotloc session)

### P1 — NEVER `git mv "$f" "$f.tmp"` in a loop to stage edits
Trick: `git ls-files | while read f; do git grep -q X -- "$f" && git mv "$f" "$f.tmp"; done`.
This corrupts the index: git records the `.tmp` rename, the originals show as
**deleted**, and after you delete the `.tmp` files the staged state is broken
(half-renamed, half-deleted). Recovery:
```bash
git reset -q HEAD                 # drop the bad staged renames
git checkout -f -- .              # restore working tree to HEAD
rm -rf aware_loc                  # remove the partial git-mv target
git status --short                # must be clean again
# ... then re-run the correct recipe above from scratch
```

### P2 — `git grep -q` inside `while read` can silently do nothing
Feeding a command substitution `FILES=$(git ls-files | while read f; do git grep -q ... && echo "$f"; done)`
into a `while read` + `sed` loop produced an **empty** file list, so sed changed
nothing and the rename looked "done" but wasn't. Always use `git grep -l`
piped **directly** to `xargs sed -i` (see recipe step 2). Verify after with
`git grep -n "oldname"` → must return nothing.

### P3 — Windows PYTHONPATH shadow
On Windows the terminal's `PYTHONPATH` is overridden by the hermes-agent venv,
so `python manage.py check` fails with `No module named 'django'` even with the
project venv activated. Fix: `export PYTHONPATH=` (empty it) BEFORE activating
the project venv / running Django commands.

### P4 — verify BEFORE committing
Run `python manage.py check` (or at minimum `python -c "import ast; ast.parse(open('aware_loc/settings.py').read())"`)
before `git commit`. A broken `DJANGO_SETTINGS_MODULE` string is invisible until
runtime — catch it early.

### P5 — tag for rollback
The user explicitly wanted both "old" and "new" runnable via tags
(`v0.1.0` old, `v0.2.0` new). Even if you only ship the new one, tag it
(`git tag -a v0.2.0`) so `git checkout v0.2.0` is always reproducible. If keeping
the old runnable too, tag current `main` as `v0.1.0` *before* the rename commit.

## Remember
- `git mv` keeps history; plain `mv` + `git add` loses the rename linkage.
- App labels ≠ project package. Only rename the package unless you want a DB
  migration.
- After push: verify `git rev-list --left-right --count origin/main...HEAD` is `0 0`.
