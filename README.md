# proprietary_vendor_oplus_camera

Prebuilt stock oplus Camera to include in custom ROM builds.

For the OnePlus 13R, follow the [Giulia extraction and build guide](giulia/README.md).
Giulia uses a separate vendor checkout at `vendor/oplus/camera-giulia`.
Giuliac uses a separate vendor checkout at `vendor/oplus/camera-giuliac`.

### Other devices

1. Clone this repo to `vendor/oplus/camera`

2. Inherit it from `device.mk` in device tree:

```
# Camera
$(call inherit-product-if-exists, vendor/oplus/camera/YOUR_DEVICE_NAME/opluscamera.mk)
```

**NOTE: if your device's folder does not exist, then copy one of the existing folders and adapt it to your device.**

3. Ensure that the PRODUCT_BRAND is either oneplus or oppo or realme and that it is not overriden by any of the safetynet hacks.
