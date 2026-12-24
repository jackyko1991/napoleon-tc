# Napoleon: Total War 繁體中文化

非官方繁體中文翻譯。玩家請到 Releases 下載 zip，解壓後執行 `install.bat`；詳見 [packaging/README.txt](packaging/README.txt)。

## Development

Needs [pixi](https://pixi.sh). Run `pixi run fonts` once.

| Command | Needs the game | What it does |
|---|---|---|
| `pixi run test` | no | tests |
| `pixi run build` | no | complete pack; stops if any string is untranslated |
| `pixi run build-check` | no | trial build with whatever is translated |
| `pixi run package v1.2.3` | no | zip with the installer |
| `pixi run extract` | yes | refresh `data/` and `source_en/` after a game update |
| `pixi run build-local` | yes | play-test build, English where untranslated |

For the last two, copy `local.example.toml` to `local.toml` and set the game folder.

**Release:** push a tag such as `v1.0.0` (`v1.0.0-beta1` for a pre-release). GitHub tests, builds, and publishes the zip.

**Translations:** `translations/strings.tsv` is keyed by a hash of the English. `translations/overrides.tsv` sets single keys
where one wording does not fit every use. `glossary/` has the agreed terms and style rules. `python tools/strings.py`
prepares, checks and merges batches of untranslated text.

This repository holds no game files. The only English from the game is the short names and terms in `glossary/`;
`data/layout.tsv` has string keys and hashes, and `data/fonts.json` has font measurements.

The game loads only `text\localisation.loc` and `text\ui.loc`, so the pack replaces both files whole, which is why a
release needs every string. It is a movie-type pack because the game reads `localisation.loc` before it loads mod packs.
