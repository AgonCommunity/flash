"""Generate a complete Pages catalog from public GitHub releases."""
import hashlib
import html
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

SITE = Path(__file__).resolve().parent
VDP = os.getenv("VDP_REPOSITORY") or "AgonPlatform/agon-vdp"
RECOVERY = "AgonCommunity/agon-recovery"


def fetch(url):
    return subprocess.check_output([
        "curl", "--fail", "--silent", "--show-error", "--location",
        "--proto", "=https", "--retry", "3", "--max-time", "120", url
    ])


def releases(repo):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Expected owner/repository")
    result = []
    page = 1
    while True:
        batch = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}"))
        result.extend(r for r in batch if not r["draft"] and not r["prerelease"])
        if len(batch) < 100:
            break
        page += 1
    if len(result) < 3:
        raise ValueError("Need three published VDP releases")
    return sorted(result, key=lambda r: r["published_at"], reverse=True)[:3]


def asset(release, name):
    item, = (a for a in release["assets"] if a["name"] == name)
    data = fetch(item["browser_download_url"])
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    if not data or len(data) != item["size"] or item.get("digest") not in (None, digest):
        raise ValueError(f"Invalid download for {release['tag_name']} {name}")
    return data


def merge(release):
    image = bytearray()
    for offset, name in [(0x1000, "bootloader"), (0x8000, "partitions"), (0x10000, "firmware")]:
        if len(image) > offset:
            raise ValueError("Overlapping ESP32 partitions")
        image.extend(b"\xff" * (offset - len(image)))
        image.extend(asset(release, name + ".bin"))
    return image


def publish(folder, key, title, version, image):
    if (image[4096:4097], image[32768:32770], image[65536:65537]) != (b"\xe9", b"\xaaP", b"\xe9"):
        raise ValueError(f"Unexpected ESP32 image layout for {title}")
    target = folder / key
    target.mkdir()
    (target / "merged.bin").write_bytes(image)
    manifest = dict(name=title, version=version, builds=[
        dict(chipFamily="ESP32", parts=[dict(path="merged.bin", offset=0)])
    ])
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(title, version, len(image))
    label = title if key == "recovery" else f"{title} {version}"
    return f'<label><input type="radio" name="type" value="{key}"> {html.escape(label)}</label>'


def main():
    with tempfile.TemporaryDirectory(dir=SITE) as tmp:
        folder = Path(tmp) / "firmware"
        folder.mkdir()
        choices = []
        links = []
        for release in releases(VDP):
            tag = release["tag_name"]
            key = "vdp-" + hashlib.sha256(tag.encode()).hexdigest()[:16]
            choices.append(publish(folder, key, "AgonCommunity VDP", tag, merge(release)))
            links.append(f'<li><a download href="firmware/{key}/merged.bin">AgonCommunity VDP {html.escape(tag)}</a></li>')
        recovery = json.loads(fetch(f"https://api.github.com/repos/{RECOVERY}/releases/latest"))
        radio = publish(folder, "recovery", "Agon recovery utility", recovery["tag_name"], asset(recovery, "merged.bin"))
        choices.append(f'<hr>{radio} (<a href="https://github.com/{RECOVERY}#preparation">requirements</a>)')
        template = (SITE / "index.template.html").read_text()
        page = template.replace("<!--RELEASES-->", "\n".join(choices))
        guide = (SITE / "documentation.template.html").read_text()
        guide = guide.replace("<!--DOWNLOADS-->", "\n".join(links))
        old = SITE / "firmware"
        if old.exists():
            old.rename(Path(tmp) / "previous")
        folder.rename(old)
        (SITE / "documentation.html").write_text(guide)
        (SITE / "index.html").write_text(page)


if __name__ == "__main__":
    main()
