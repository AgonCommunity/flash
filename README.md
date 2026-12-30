# Agon VDP installer

[Open the programmer](https://agoncommunity.github.io/flash/) · [Flashing guide](https://agoncommunity.github.io/flash/documentation.html)

In Settings → Pages, select GitHub Actions. Run **Refresh firmware and deploy Pages** manually from Actions on main. The workflow needs permission to push to main and deploy to github-pages.

Set the Actions repository variable `VDP_REPOSITORY` to a public GitHub owner/repository to override `AgonPlatform/agon-vdp`. The three newest published releases by publication time (excluding drafts and prereleases) must each provide bootloader.bin, partitions.bin and firmware.bin for the same ESP32 layout. Recovery comes from the latest AgonCommunity/agon-recovery release.

Run `python3 refresh.py` with curl installed to rebuild site/firmware and both HTML pages from the templates. The generator verifies asset sizes, available SHA-256 digests and image headers before replacing the catalog. Only the current four images remain in the checkout. Previous commits retain their historical files.

Preview with `python3 -m http.server 8000 --directory site` at http://localhost:8000/.

Based on [envenomator’s installer and documentation](https://github.com/envenomator/envenomator.github.io) and [ESP Web Tools](https://esphome.github.io/esp-web-tools/).
