"""Verify a signed APK locally or publish a reviewed GitHub draft."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
APPS = json.loads((ROOT / "android.json").read_text())
TOOLS = Path(os.environ["ANDROID_HOME"]) / "build-tools/35.0.0"
REPO = "Sqube-Groups/apps"


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def verify(path, app):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != app["sha256"]:
        raise ValueError("Unexpected APK digest")
    cert = run(TOOLS / "apksigner", "verify", "--print-certs", path)
    if re.findall(r"Signer #\d+ certificate SHA-256 digest: (\w+)", cert) != [app["certificate"]]:
        raise ValueError("Unexpected signing identity")
    info = run(TOOLS / "aapt", "dump", "badging", path).splitlines()[0]
    fields = dict(re.findall(r"(\w+)='([^']*)'", info))
    if (fields["name"], fields["versionCode"], fields["versionName"]) != (
            app["package"], str(app["code"]), app["version"]):
        raise ValueError("Wrong package or version")
    print("Verified", info)


def publish(slug):
    app = APPS[slug]
    tag = slug + "-" + app["version"]
    if not re.fullmatch(r"[a-z-]+-\d+(?:\.\d+)+", tag):
        raise ValueError("Invalid tag")
    api = f"repos/{REPO}/releases"
    pages = run("gh", "api", "--paginate", api, "--jq", ".[] | @json")
    release, = [json.loads(row) for row in pages.splitlines() if json.loads(row)["tag_name"] == tag]
    asset, = release["assets"]
    if not release["draft"] or release["prerelease"] or asset["name"] != tag + ".apk":
        raise ValueError("Expected a single APK on a new draft")
    ref = f"repos/{REPO}/git/matching-refs/tags/{tag}"
    if any(t["ref"] == "refs/tags/" + tag for t in json.loads(run("gh", "api", ref))):
        raise ValueError("Tag already exists")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / asset["name"]
        with path.open("wb") as out:
            subprocess.run(["gh", "api", asset["url"], "-H", "Accept: application/octet-stream"],
                           stdout=out, check=True)
        verify(path, app)
    endpoint = api + "/" + str(release["id"])
    fresh = json.loads(run("gh", "api", endpoint))
    if any(fresh[key] != release[key] for key in ("draft", "tag_name", "target_commitish", "updated_at", "body", "name")) or [a["id"] for a in fresh["assets"]] != [asset["id"]]:
        raise ValueError("Draft changed during verification")
    print(run("gh", "api", "-X", "PATCH", endpoint, "-F", "draft=false", "--jq", ".html_url"))


if __name__ == "__main__":
    if len(sys.argv) == 3:
        verify(Path(sys.argv[2]), APPS[sys.argv[1]])
    elif len(sys.argv) == 2 and os.getenv("GITHUB_REF") == "refs/heads/main":
        publish(sys.argv[1])
    else:
        sys.exit("Usage: python3 release.py SLUG FILE.apk")
