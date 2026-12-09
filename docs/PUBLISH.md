# Publish MijiaDesktop

Origin is the staging forge and may stay private. The intended public repository is:

https://github.com/BABYSHARPYIN/MijiaDesktop

License in the tree is GPL-3.0-or-later. README and NOTICE are the release text.

## If GitHub creation is not available from the agent

From a machine logged in as BABYSHARPYIN. Origin is already published (private staging):

```bash
git clone https://origin.cursor.com/git/yinruizuishuai/MijiaDesktop.git MijiaDesktop
cd MijiaDesktop
gh repo create BABYSHARPYIN/MijiaDesktop --public --source . --remote github --description "Unofficial web and macOS client for Xiaomi Mi Home" --push
```

If the GitHub repo already exists empty:

```bash
git remote add github https://github.com/BABYSHARPYIN/MijiaDesktop.git
git push -u github main
```

Do not force-push. Do not commit `.venv`, `node_modules`, or `~/.config/mijia-api/auth.json`.

## After it is public

The GitHub About description can repeat the README disclaimer: unofficial, not affiliated with Xiaomi, GPL-3.0-or-later.

## macOS DMG

Do not commit the `.dmg`, the `.app`, or the PyInstaller `mijia-api` binary. They belong on a GitHub Release only. The license is still GPL-3.0-or-later; the app Resources include `LICENSE`, `NOTICE`, and `THIRD_PARTY.md` (mijiaAPI, Tauri, PyInstaller).

Linux runners, including the `smoke` workflow on `ubuntu-latest`, cannot produce this binary. There is no cross-compile path in this repo.

### GitHub Actions

`.github/workflows/macos-dmg.yml` runs on `macos-latest` (Apple Silicon) when you start it with **Run workflow**, and again when a Release is published. A published Release gets the DMG attached automatically. The artifact is also downloadable from the workflow run.

An Intel Mac is not built by that job. Build it locally and upload the second DMG next to the arm64 one.

### Build on a Mac, then upload

Needs Xcode command line tools, Rust 1.92 or newer (`rustup update stable`), Node, and Python >= 3.10. From a checkout (the owner's tree is `/Users/rio/Desktop/Project/MijiaDesktop` after `git pull`):

```bash
xcode-select --install
./scripts/agent-bootstrap.sh
./scripts/build-mac.sh
```

The script prints the `.app` and `.dmg` paths under `apps/desktop/src-tauri/target/release/bundle/`. Then, with `gh` logged in as someone who can publish the repo:

```bash
gh release create v0.1.0 --title "v0.1.0" --notes "See NOTICE and THIRD_PARTY.md. Unsigned macOS DMG. Scan the Mi Home QR to sign in."
gh release upload v0.1.0 apps/desktop/src-tauri/target/release/bundle/dmg/*.dmg
```

If the Release already exists, skip `release create` and only run `release upload`. Name Intel and Apple Silicon files apart if both are uploaded (`MijiaDesktop_*_aarch64.dmg` and `MijiaDesktop_*_x64.dmg` are Tauri's usual names).

The DMG is not notarized. Tell people that Gatekeeper may require Control-click → Open the first time.
