# Hizura's Camoufox build

A fork of [daijro/camoucat](https://github.com/daijro/camoucat) (Camoufox) that builds the
browser on GitHub's free runners, with Hizura's own patches on top.

- **Build:** Actions → "Hizura build" → Run workflow (target `macos`, arch `arm64` by default).
  A build takes about 2–3 hours. The package is uploaded as the run's artifact.
- **Our patches:** put `*.patch` files (against the Firefox source tree, the same format as
  `browser/patches/`) in `hizura/patches/`. The workflow copies them into `browser/patches/`
  before the tree is prepared, so they apply after upstream's.
- **Upstream:** sync the fork from GitHub's "Sync fork" button; nothing here touches upstream's
  own files except that the copy happens at build time.
