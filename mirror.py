#!/usr/bin/env python3
"""Copy Mozilla's translation models for Bilby's languages, and describe the copies.

    python3 mirror.py OUT_DIR TAG

Reads Mozilla's public list of the models Firefox's translator uses (its Remote
Settings collection `translations-models-v2`), takes for each of Bilby's languages
the newest released model in each direction with English, fetches every file, and
checks it against the checksum Mozilla publishes for it: as fetched (compressed) and
as unpacked. What is written to OUT_DIR is the files, each named
`<from>-<to>.<Mozilla's name>.zst`, byte for byte as Mozilla serves them, and
`index.json`, which names each with its size and checksums and the address it will
have as a file of this repository's release TAG.

Nothing is changed in any file. The models are Mozilla's, under the MPL-2.0 (see
LICENSE and README.md). It needs Python and the `zstd` program.
"""

import hashlib
import json
import os
import subprocess
import sys
import urllib.request

RECORDS = "https://firefox.settings.services.mozilla.com/v1/buckets/main/collections/translations-models-v2/records"
FILES = "https://firefox-settings-attachments.cdn.mozilla.net/"
REPOSITORY = "AndrewGBest/bilby-language-packs"
# Bilby's languages other than English, as Mozilla names them. Chinese is written
# two ways; Bilby's own Chinese is the simplified one.
LANGUAGES = ["es", "fr", "de", "pt", "it", "ru", "zh-Hans", "ja", "ko", "hi", "ar"]
# The generation of model files Bilby's engine reads.
MAJOR = 3
KINDS = {"model", "vocab", "srcvocab", "trgvocab", "lex"}
# What Mozilla writes on a model that everyone is given, or everyone on one kind of device.
RELEASED = {"", "env.appinfo.OS == 'Android'", "env.appinfo.OS != 'Android'"}
# Which build to take where there are several, first choice first.
PREFERRED = ["base-memory", "tiny", "base"]


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "bilby-language-packs mirror"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        return answer.read()


def version_of(record):
    return tuple(int(part) if part.isdigit() else 0 for part in record["version"].split("."))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out, tag = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    records = json.loads(fetch(RECORDS))["data"]
    packs = []
    for language in LANGUAGES:
        for source, target in (("en", language), (language, "en")):
            ours = [
                r for r in records
                if r["sourceLanguage"] == source and r["targetLanguage"] == target
                and r["fileType"] in KINDS and version_of(r)[0] == MAJOR
                # Released to everyone: not a model only a test channel is given. (A
                # model given to one kind of device and not another is released.)
                and r.get("filter_expression", "") in RELEASED
            ]
            if not ours:
                sys.exit(f"Mozilla lists no released model from {source} to {target}")
            newest = max(version_of(r) for r in ours)
            ours = [r for r in ours if version_of(r) == newest]
            # Where Mozilla has two builds of that version (a larger one for
            # computers, a smaller for phones), the smaller: Bilby translates a few
            # sentences at a time, on whatever the device is.
            build = min({r["architecture"] for r in ours}, key=lambda a: PREFERRED.index(a) if a in PREFERRED else 99)
            ours = sorted((r for r in ours if r["architecture"] == build), key=lambda r: r["name"])
            kinds = {r["fileType"] for r in ours}
            if "model" not in kinds or not ("vocab" in kinds or {"srcvocab", "trgvocab"} <= kinds):
                sys.exit(f"the model from {source} to {target} is not whole: {sorted(kinds)}")
            files = []
            for record in ours:
                attachment = record["attachment"]
                name = f"{source}-{target}.{record['name']}.zst"
                path = os.path.join(out, name)
                if not os.path.exists(path):
                    data = fetch(FILES + attachment["location"])
                    with open(path, "wb") as f:
                        f.write(data)
                data = open(path, "rb").read()
                if hashlib.sha256(data).hexdigest() != attachment["hash"] or len(data) != attachment["size"]:
                    os.remove(path)
                    sys.exit(f"{name} is not the file Mozilla describes")
                unpacked = subprocess.run(["zstd", "-d", "-c", path], check=True, capture_output=True).stdout
                if hashlib.sha256(unpacked).hexdigest() != record["decompressedHash"] or len(unpacked) != record["decompressedSize"]:
                    sys.exit(f"{name} does not unpack to the file Mozilla describes")
                files.append({
                    "name": record["name"],
                    "url": f"https://github.com/{REPOSITORY}/releases/download/{tag}/{name}",
                    "size": attachment["size"],
                    "sha256": attachment["hash"],
                    "unpacked_size": record["decompressedSize"],
                    "unpacked_sha256": record["decompressedHash"],
                })
                print(f"{name}: {attachment['size']} bytes, checked")
            packs.append({
                "from": source,
                "to": target,
                "version": ".".join(str(n) for n in newest),
                "build": build,
                "files": files,
            })
    index = {"format": 1, "models": "Mozilla, MPL-2.0", "release": tag, "packs": packs}
    with open(os.path.join(out, "index.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, indent=1)
        f.write("\n")
    total = sum(file["size"] for pack in packs for file in pack["files"])
    print(f"{len(packs)} packs, {total / 1e6:.0f} MB to download in all")


if __name__ == "__main__":
    main()
