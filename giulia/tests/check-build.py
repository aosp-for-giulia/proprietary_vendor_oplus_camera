#!/usr/bin/env python3
"""Check the assembled Giulia camera stack from the Android source root."""

import hashlib
from pathlib import Path
import subprocess
from zipfile import ZipFile

src = Path(__file__).resolve().parents[1] / "blobs/proprietary/system_ext"
out = Path("out/target/product/giulia/system_ext")
tools = Path("out/host/linux-x86/bin")


def digest(path):
    return hashlib.sha256(path.read_bytes()).digest()


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def run(tool, *args):
    return subprocess.check_output([tools / tool, *args], text=True)


def apk(name):
    directory = "app" if name == "OplusPermissions" else "priv-app"
    return out / directory / name / (name + ".apk")


def manifest(name):
    return run("aapt2", "dump", "xmltree", apk(name), "--file", "AndroidManifest.xml")


signers = set()
for name in ("OplusCamera", "OppoGallery2", "AIUnit", "OplusAppPlatform", "OplusPermissions"):
    info = run("apksigner", "verify", "--print-certs", apk(name))
    certs = [s for s in info.splitlines() if "certificate SHA-256 digest:" in s]
    check(len(certs) == 1, f"Unexpected signer count for {name}")
    signers.update(certs)
check(len(signers) == 1, "Inconsistent platform signatures")

permission = "com.oplus.permission.safe.AUTHENTICATE"
gallery = manifest("OppoGallery2")
aiunit = manifest("AIUnit")
for token in (permission, "com.oplus.aiunit", "cloud_ai_remove", "ai_interact_segment",
              "com.oplus.gallery.pictureeditorpage.PhotoEditorActivity"):
    check(token in gallery, f"Gallery lacks {token}")
for token in (permission, "com.oplus.aiunit.core.AIUnitService",
              "com.oplus.aiunit.download.service.AIUnitDownloadService"):
    check(token in aiunit, f"AIUnit lacks {token}")
check(permission in manifest("OplusPermissions"), "Missing authentication permission")
check("uses-library:'com.oplus.camera.unit.sdk'" in run("aapt2", "dump", "badging", apk("OplusCamera")),
      "Camera SDK is not required")
for suffix in ("", ".adapter"):
    jar = Path("framework") / f"com.oplus.camera.unit.sdk{suffix}.jar"
    with ZipFile(src / jar) as original, ZipFile(out / jar) as built:
        for entry in original.namelist():
            if entry.endswith(".dex"):
                check(original.read(entry) == built.read(entry), f"SDK changed in {jar}")
libs = list((src / "priv-app/AIUnit/lib/arm64").glob("*.so"))
check(len(libs) == 9, "Incomplete AIUnit extraction")
for lib in libs:
    check(digest(lib) == digest(out / lib.relative_to(src)), f"JNI mismatch for {lib.name}")
for name in ("OppoGallery2", "OplusCamera"):
    with ZipFile(apk(name)) as built, ZipFile(src / apk(name).relative_to(out)) as original:
        for entry in original.namelist():
            if entry.startswith(("lib/", "assets/tbluniformeditor/")):
                check(original.read(entry) == built.read(entry), f"Changed {name} payload {entry}")
print("Camera, Gallery, AIUnit, permissions, JNI and SDK checks passed")
