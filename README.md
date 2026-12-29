# Iron Verdict for Android

**[Download the app](https://github.com/hhvjiiv/iron-verdict/raw/android/iron-verdict.apk)** (235 MB)

1. Open the file when the download is finished
2. Android asks whether to allow apps from this source. Allow it and tap **Install**. Play Protect may show a warning because the app does not come from the store

Needs Android 7 or newer on a 64-bit phone. All maps are included, nothing is downloaded while playing. The app plays online together with everyone who uses the browser version, and against bots when the server is not available.

It does not run on iPhones.

Sounds, scans and fonts made by others are listed in the [credits](https://github.com/hhvjiiv/iron-verdict/blob/main/docs/CREDITS.md).

## For the next version

On branch `source`, raise `version/code` in `game/export_presets.cfg` and run `python3 tools/release.py apk --server=wss://<address of the server>`. Sign it with the same key as this version (`IV_KEYSTORE`, `IV_KEY_ALIAS`, `IV_KEY_PASS`), the owner keeps the key file. With any other key, Android refuses to install the update over this version, and players would have to remove the app first, which deletes their level.

Then replace `iron-verdict.apk` on this branch. It is kept in Git LFS because of its size.
