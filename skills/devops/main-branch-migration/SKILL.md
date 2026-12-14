---
name: main-branch-migration
description: Migrate GitHub repo default branch from master to main.
version: 0.1.0
author: tomekdot, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
---

# main-branch-migration

Migrate a GitHub repository's default branch from `master` to `main`: create `main`, push it, switch the default, and delete `master` from the remote.

## When to Use

- User asks to rename/migrate the default branch from `master` to `main`
- User wants to switch CI/PR default target to `main`
- Don't use for: repos where `main` already exists or has divergent history (requires manual merge first)

## Prerequisites

- Authenticated with GitHub (`gh auth status`)
- Git remote pointing at github.com
- Local working tree clean or changes committed (no uncommitted work on `master`)
- Terminal runs bash (git-bash/MSYS on Windows)

## Quick Reference

| Step | Command |
|------|---------|
| Verify clean state | `git status --short` |
| Create `main` from `master` | `git checkout -b main` |
| Push `main` | `git push -u origin main` |
| Set default branch | `gh repo edit --default-branch main` |
| Delete remote `master` | `git push origin --delete master` |
| Delete local `master` | `git branch -d master` |
| Update local tracking | `git fetch origin` |

## Procedure

### 1. Preflight

```bash
# Confirm clean working tree
git status --short

# Confirm gh auth is valid
gh auth status

# Check current branches
git branch -a
```

Abort if there are uncommitted changes — commit or stash them first.

### 2. Create `main` from `master`

```bash
# Create and switch to main
git checkout -b main
```

This creates `main` pointing at the same commit as `master`.

### 3. Push `main` to GitHub

```bash
git push -u origin main
```

The `-u` flag sets upstream tracking so future `git push`/`git pull` work without arguments.

### 4. Set `main` as the default branch

```bash
gh repo edit --default-branch main
```

This changes the repo's default branch on GitHub. All new PRs, clones, and CI workflows now target `main`.

### 5. Delete `master` from the remote

```bash
git push origin --delete master
```

This removes the `master` branch from the remote repository.

### 6. Clean up local `master` (optional)

```bash
# Delete local master branch
git branch -d master

# Update remote-tracking refs
git fetch origin
```

Skip this if you want to keep a local `master` copy.

## Pitfalls

- Do NOT delete `master` before setting `main` as default — GitHub will revert to `master` if the current default is deleted without a replacement
- Do NOT use `git push origin master --delete` without first ensuring `main` is the default — the push will fail or leave the repo with no default branch
- If `main` already exists remotely with a different history, `git checkout -b main` will fail — you need to merge or rebase first
- CI workflows and PR templates may reference `master` — update them after migration (check `.github/workflows/` and `CONTRIBUTING.md`)
- Bookmarks in your IDE or local clones still point at `master` — clone fresh or update remotes
- On Windows, use `C:/Users/<user>/...` paths for native git/python commands

## Verification

- Default branch is `main`: `gh repo view --json defaultBranchRef`
- `master` is gone from remote: `git ls-remote origin 'refs/heads/*'` — should not list `master`
- `main` exists and tracks `origin/main`: `git branch -vv`
- CI passes on `main`: `gh pr checks` (if applicable)
- All collaborators clone fresh or run `git remote set-head origin --auto`
