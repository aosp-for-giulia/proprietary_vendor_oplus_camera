#!/usr/bin/env python3
"""Check the assembled Giulia camera stack from the Android source root."""

import hashlib
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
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
decode_permission = "oppo.permission.OPPO_COMPONENT_SAFE"
check(f"uses-permission: name='{decode_permission}'" in
      run("aapt2", "dump", "permissions", apk("OplusCamera")),
      "Camera cannot bind to Gallery's predecode service")
check(decode_permission in manifest("OplusPermissions"), "Missing Gallery decode permission")

framework = out.parent / "system/framework/oplus-fwk.jar"
api = ET.fromstring(run("dexdump", "-l", "xml", framework))
level = api.find("./package[@name='com.oplus.util']/class[@name='OplusPlatformLevelUtils']")
check(level is not None, "Missing Gallery performance level API")
for name, result, args in (
    ("getInstance", "com.oplus.util.OplusPlatformLevelUtils", ["android.content.Context"]),
    ("getPlatformLevel", "int", ["int"]),
    ("getPlatformAnimationLevel", "int", []),
    ("getPlatformGaussianLevel", "int", []),
):
    method = level.find(f"method[@name='{name}'][@visibility='public']")
    check(method is not None and method.get("return") == result
          and method.get("static") == ("true" if name == "getInstance" else "false")
          and [arg.get("type") for arg in method.findall("parameter")] == args,
          f"Missing or incompatible OplusPlatformLevelUtils.{name}")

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
