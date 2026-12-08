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
