# OnePlus 13R Camera and Gallery

The Android 16 port uses Camera 6.070.230, Gallery 16.50.8 and AIUnit 16.2.5 from CPH2691 OxygenOS build 1789125727395.

## Source and vendor checkouts

Place this repository at `vendor/oplus/camera`. Keep Giulia's generated vendor tree in a separate private repository at `vendor/oplus/camera-giulia`. The source tree holds the extraction list, patches, configuration and tests. The vendor tree holds the generated build files, APKs, libraries, SDK jars, resources and OEM licenses. Keep the entire vendor tree private.

Use either a checkout of the matching vendor repository with Git LFS or a local dump containing my_product, my_stock, system, system_ext, vendor and odm. When migrating an older checkout, move any existing `giulia/blobs` directory outside the Android source tree to avoid duplicate modules.

To extract from a dump, run these commands from the Android root. The flag allows extract-utils to copy the stock camera licenses to the private tree.

```sh
(cd vendor/oplus/camera/giulia && ./extract-files.py --allow-prohibited-files /path/to/dump)
```

To regenerate only the build files from existing vendor files, run `./setup-makefiles.py` in `vendor/oplus/camera/giulia`. The generated product makefile is `vendor/oplus/camera-giulia/camera-giulia-vendor.mk`.

When updating firmware, refresh the OTA version and product series from `my_product/build.prop` and the release flag from `odm/build.prop`. Verify the APK patches and AIUnit JNI list. The device vendor trees still supply camera tuning and the HAL.

## Integration

Inherit `vendor/oplus/camera/giulia/opluscamera.mk` from the device product. It includes the shared camera SELinux policy and Giulia's vendor and system_ext rules. Use the matching SM8650 common tree and `hardware/oplus`. The common setup hook applies its pinned source bundle. Check that it succeeds before building.

```sh
source build/envsetup.sh
lunch lineage_giulia-bp4a-user
m OplusCamera OppoGallery2 AIUnit OplusAppPlatform OplusPermissions oplus-fwk \
  com.oplus.camera.unit.sdk com.oplus.camera.unit.sdk.adapter \
  framework-minus-apex libandroid_runtime libcameraservice selinux_policy \
  system_ext_seapp_contexts system_ext_property_contexts product-build.prop
python3 vendor/oplus/camera/giulia/tests/check-build.py
```

Flash a complete matching user build for device testing. Sideloading the APKs alone leaves the framework, permissions, init scripts, native libraries and policy unchanged.

## Stock boundaries

* Camera retains OxygenOS capture timing, exposure selection, zoom readiness and both original Camera Unit SDK jars. A product symlink satisfies the SDK face beauty library probe. The Camera APK uses the default font, platform haptics and a required SDK declaration.
* The APS client retains the Java HEIF handoff workaround. The previous port identified the native HEIF wrapper path as incompatible. Validate HEIF independently of JPEG.
* Gallery uses its UI thread animations for photo transitions, springs and popup menus because the OxygenOS render thread APIs are absent. It keeps its receiver, editor theme and Live Photo compatibility patches. Camera and Gallery retain their component permission checks. OplusPermissions, Gallery and AIUnit need the same platform certificate for the model download service.
* AIUnit has private arm64 libraries and ships some detectors. The stock configuration also references downloadable and cloud models. The package does not provide offline equivalents for those services. OSense accepts the Gallery request type but does not implement vendor CPU boosts.

## Device checks

Run `giulia/tests/watch-device.sh` from this repository with an authorized phone. In another terminal record logcat during the test. Keep the original photos until edits and saved copies have been checked.

1. Start Camera cold. Take at least 20 rear HDR photos, open each thumbnail immediately and return to preview. Repeat while moving across the lens boundaries. Check final JPEGs at full resolution, look for growing Graphics memory after each cycle and check logcat for process deaths, lowmemorykiller reports and APS timeouts.
2. Check front and rear Portrait, HEIF, RAW, Live Photos, night, burst, flash, lens switching and video at each supported frame rate. Compare focus, output, stabilization, duration and audio with stock.
3. Scan a QR code in Camera, then select text and a subject in Gallery. While the tools are active, check `adb shell ps -AZ | grep com.oplus.aiunit` for the `priv_app` domain on the main and worker processes. Check logcat for library loading failures under AIUnit's Engine and Plugin directories.
4. Connect to power and Wi-Fi, then open a saved image in Gallery. Check `adb shell dumpsys jobscheduler com.oplus.aiunit` for update job 1001. Request Retouch and Remover separately. Verify download progress and completion, apply each effect, reopen the saved copies and repeat after a reboot. Capture logcat from startup so that the first configuration request and any retry delay are visible.
5. Verify lockscreen capture, third-party capture intents and SELinux enforcing mode. Check logcat for access denials and permission failures.
6. Open Gallery directly and tap a thumbnail in the grid. Swipe between photos, return to the grid and repeat from an album. Open the overflow menu on both the grid and photo pages. Check that transitions finish and that the menus respond to taps.
7. With fresh Camera preferences, check that Auto HDR starts off in Photo mode on both cameras. Enable it on the rear camera, force-stop Camera and reopen it. Verify that rear Auto HDR stays on and front Auto HDR stays off. Reverse the two settings and verify both again after rebooting.
