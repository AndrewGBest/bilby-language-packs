# Language packs for Bilby

[Bilby](https://github.com/AndrewGBest/Bilby) can translate what people wrote about an
app into your language. It does that on your device: no part of a review is sent
anywhere to be translated. What it needs for it is a "language pack" for each
direction between English and another language, which it fetches from here the first
time you ask for a translation, and only then.

## What is here

The packs are the open translation models Firefox's own translator uses, made by
**Mozilla** and distributed by them under the **Mozilla Public License 2.0** (see
[LICENSE](LICENSE); Mozilla's project is at <https://github.com/mozilla/translations>).
They are kept here because Mozilla's own hosting is provisioned for Firefox, not for
other programs. **Nothing in any file is changed**: each is byte for byte the file
Mozilla serves, and is checked against the checksum Mozilla publishes for it, as
fetched and as unpacked, before it is put here.

- The files are attached to this repository's [releases](../../releases), each named
  `<from>-<to>.<Mozilla's name>.zst` (Zstandard-compressed, as Mozilla serves them).
- [`index.json`](../../blob/published/index.json), on the `published` branch, is the
  list Bilby reads: each pack, its files, their sizes and SHA-256 checksums (as
  fetched and as unpacked) and where each is. Bilby checks both checksums of every
  file before it uses a pack.

Languages: Spanish, French, German, Portuguese, Italian, Russian, Chinese
(simplified), Japanese, Korean, Hindi and Arabic, each to and from English. A
translation between two of them goes through English, with two packs. A pack is about
14 to 37 MB to fetch.

## How it is kept up to date

`python3 mirror.py OUT_DIR TAG` reads Mozilla's public list of models, takes the newest
released model for each direction, fetches and checks every file, and writes
`index.json` for a release named `TAG`. The files are then attached to that release and
`index.json` is put on the `published` branch. Older releases stay, so a copy of Bilby
that read an older list can still fetch what it names.

## Not affiliated

This repository is not Mozilla's and is not endorsed by Mozilla. "Firefox" and
"Mozilla" are trademarks of the Mozilla Foundation, named here only to say whose
work the models are.
