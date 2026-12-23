# Recovery & Backup Guide

## Health Checks
Run `./studio doctor` for a quick local inventory, or `./studio doctor --deep` to verify Python/Node lockfile versions, browser availability, OCR initialization, and SHA-256 hashes of all 16 pinned model files.
- Use `./studio doctor --deep --strict` in CI or after fresh setup (exits `0` only if all core + optional packs are present and valid).

## Protect & Relink Projects
1. Before moving source media across folders or machines:
   ```sh
   ./studio manifest projects/my-reel/edit.json projects/my-reel/ids.json
   ```
2. After moving media:
   ```sh
   ./studio relink projects/my-reel/edit.json projects/my-reel/relinked.json projects/my-reel/ids.json /new/media/folder
   ```
   `relink` verifies SHA-256 digests and refuses substituted files with mismatched bytes.
3. Keep `edit.json`, `ids.json`, stems, and custom assets backed up outside `.cache/`.

## Resetting Caches or Reinstalling Models
- Bypass preview reuse for one render: `GRAPHY_NO_REUSE=1 ./studio preview EDIT.json`
- Clear render caches safely when idle: `rm -rf .cache/media`
- Re-verify or repair downloaded AI models without reinstalling packages:
  ```sh
  ./bootstrap --models-only
  ```
- Reinstall CC0 SFX / OCR extras:
  ```sh
  ./setup-extras all
  ```
