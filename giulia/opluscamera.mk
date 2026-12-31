# OnePlus 13R camera, shared SDK and Gallery
LOCAL_PATH := vendor/oplus/camera/giulia

PRODUCT_PACKAGES += AIUnit android.hardware.graphics.common-V3-ndk.vendor

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/com.oplus.app-features.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/extension/com.oplus.app-features.xml \
    $(LOCAL_PATH)/configs/permissions/gallery.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/oplus-gallery.xml \
    $(LOCAL_PATH)/configs/permissions/oplus_google_lens_config.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/oplus_google_lens_config.xml \
    $(LOCAL_PATH)/configs/permissions/privapp-permissions-oplus.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/privapp-permissions-oplus.xml \
    $(LOCAL_PATH)/init/camera_rus.rc:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/init/camera_rus.rc

# CameraService passes the client identity to the OPlus HAL for privileged streams.
$(call soong_config_set,camera,package_name,com.oplus.packageName)
$(call soong_config_set,camera,allow_nonincreasing_timestamps,true)
$(call soong_config_set_bool,camera,override_format_from_reserved,true)

PRODUCT_VENDOR_PROPERTIES += \
    persist.vendor.camera.privapp.list=com.oplus.camera \
    vendor.camera.skip_unconfigure.packagelist=com.oplus.camera

PRODUCT_SYSTEM_EXT_PROPERTIES += \
    ro.build.version.oplus.api=38 \
    ro.build.version.oplus.sub_api=50 \
    ro.oplus.system.camera.name=com.oplus.camera \
    ro.oplus.camera.speechassist=true

# AIUnit uses the source firmware version and series for model configuration.
PRODUCT_PRODUCT_PROPERTIES += \
    ro.build.version.ota=CPH2691_11.A.01_001_202609111849 \
    ro.oplus.product.series=OnePlus_Ace_Series

ifeq ($(TARGET_BUILD_VARIANT),user)
PRODUCT_PRODUCT_PROPERTIES += ro.build.release_type=true
endif

PRODUCT_PRODUCT_PROPERTIES += \
    ro.build.version.oplusrom=V16.1.0 \
    ro.com.google.lens.oem_camera_package=com.oplus.camera \
    ro.com.google.lens.oem_image_package=com.oneplus.gallery \
    oplus.software.camera.10bit=1 \
    ro.oplus.camera.facing.front.need.disable.nfc=1

$(call inherit-product, hardware/oplus/oplus-fwk/oplus-fwk.mk)
$(call inherit-product, vendor/oplus/camera-giulia/camera-giulia-vendor.mk)

# Camera SELinux policy
include vendor/oplus/camera/sepolicy/SEPolicy.mk
BOARD_SEPOLICY_M4DEFS += oplus_camera_giulia=true
BOARD_VENDOR_SEPOLICY_DIRS += vendor/oplus/camera/giulia/sepolicy/vendor
SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS += vendor/oplus/camera/giulia/sepolicy/private
