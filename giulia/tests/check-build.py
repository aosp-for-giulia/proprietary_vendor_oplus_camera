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


def check_method(owner, name, result, *args, static=False):
    package, _, cls = owner.rpartition(".")
    tag = "constructor" if name == "<init>" else f"method[@name='{name}']"
    methods = api.findall(f"./package[@name='{package}']/class[@name='{cls}']/{tag}")
    check(any(m.get("visibility") == "public" and m.get("return") == result
              and m.get("static") == str(static).lower()
              and [a.get("type") for a in m.findall("parameter")] == list(args)
              for m in methods), f"Missing or incompatible {owner}.{name}")


level = "com.oplus.util.OplusPlatformLevelUtils"
check_method(level, "getInstance", level, "android.content.Context", static=True)
check_method(level, "getPlatformLevel", "int", "int")
check_method(level, "getPlatformAnimationLevel", "int")
check_method(level, "getPlatformGaussianLevel", "int")
job = "com.oplus.app.job.OplusJobInfo$Builder"
check_method(job, "<init>", None, "android.app.job.JobInfo$Builder")
check_method(job, "setRequiresChargingRestriction", "void", "boolean")
check_method("com.oplus.osense.eventinfo.EventConfig", "getEventSet", "java.util.Set")
event = "com.oplus.wrapper.util.StatsEvent"
builder = event + "$Builder"
check_method(event, "newBuilder", builder, static=True)
check_method(builder, "setAtomId", builder, "int")
check_method(builder, "usePooledBuffer", builder)
for method, arg in (("writeInt", "int"), ("writeLong", "long"), ("writeFloat", "float"),
                    ("writeString", "java.lang.String")):
    check_method(builder, method, builder, arg)
check_method(builder, "build", event)
check_method("com.oplus.wrapper.util.StatsLog", "write", "void", event, static=True)
factory = "com.oplus.shortcuts.AppPredictorFactory"
predictor = "com.oplus.wrapper.app.prediction.AppPredictor"
check_method(factory, "<init>", None, "android.content.Context", "java.lang.String",
             "android.content.IntentFilter", "boolean")
check_method(factory, "create", predictor, "android.os.UserHandle")
loader = "com.oplus.shortcuts.ShortcutLoader"
check_method(loader, "<init>", None, "android.content.Context", predictor,
             "android.os.UserHandle", "android.content.IntentFilter",
             "java.util.function.Consumer")
check_method(loader, "queryShortcuts", "void",
             "com.oplus.shortcuts.chooser.DisplayResolveInfo[]")
target = "com.oplus.shortcuts.chooser.TargetInfo"
check_method(target, "prepareIntentForCrossProfileLaunch", "void", "android.app.Activity",
             "android.content.Intent", "int", static=True)
check_method(target, "mergeRefinementIntoMatchingBaseIntent", "android.content.Intent",
             "android.content.Intent", "android.content.Intent", static=True)
display = "com.oplus.shortcuts.chooser.DisplayResolveInfo"
check_method(display, "newDisplayResolveInfo", display, "android.content.Intent",
             "android.content.pm.ResolveInfo", "java.lang.CharSequence",
             "java.lang.CharSequence", "android.content.Intent", static=True)
check_method("com.oplus.shortcuts.chooser.SelectableTargetInfo", "newSelectableTargetInfo",
             target, display, "android.content.pm.ResolveInfo", "android.content.Intent",
             "android.content.ComponentName", "java.lang.CharSequence",
             "android.graphics.drawable.Icon", "android.os.Bundle", "float",
             "android.content.pm.ShortcutInfo",
             "com.oplus.wrapper.app.prediction.AppTarget", "android.content.Intent",
             static=True)
policy = (out / "etc/selinux/system_ext_sepolicy.cil").read_text()
check("(allow platform_app app_data_file (file (execute)))" in policy,
      "Gallery cannot execute downloaded editor libraries")

seapp = (out / "etc/selinux/system_ext_seapp_contexts").read_text().splitlines()
for process in ("com.oplus.aiunit", "com.oplus.aiunit:worker*"):
    selectors = {"user=_app", "isPrivApp=true", "seinfo=platform", f"name={process}",
                 "domain=priv_app", "type=privapp_data_file", "levelFrom=user"}
    check(any(selectors.issubset(line.split()) for line in seapp), f"Missing policy for {process}")

props = (out.parent / "product/etc/build.prop").read_text().splitlines()
for prefix in ("ro.build.version.ota=CPH2691_", "ro.oplus.product.series=OnePlus_Ace_Series",
               "ro.build.release_type=true"):
    check(any(line.startswith(prefix) for line in props), f"Missing AIUnit property {prefix}")

camera = run("aapt2", "dump", "badging", apk("OplusCamera"))
check("versionCode='60001'" in camera.splitlines()[0],
      "Re-extract Giulia Camera with the version bump so it supersedes test builds at 60000")
check("uses-library:'com.oplus.camera.unit.sdk'" in camera,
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
