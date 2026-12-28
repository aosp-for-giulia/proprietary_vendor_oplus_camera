LOCAL_PATH := $(call my-dir)

ifeq ($(TARGET_DEVICE),giulia)
include $(CLEAR_VARS)
LOCAL_MODULE := AIUnit
LOCAL_MODULE_CLASS := APPS
LOCAL_MODULE_SUFFIX := $(COMMON_ANDROID_PACKAGE_SUFFIX)
LOCAL_SRC_FILES := blobs/proprietary/system_ext/priv-app/AIUnit/AIUnit.apk
LOCAL_SYSTEM_EXT_MODULE := true
LOCAL_PRIVILEGED_MODULE := true
LOCAL_CERTIFICATE := platform
LOCAL_DEX_PREOPT := false
LOCAL_OPTIONAL_USES_LIBRARIES := \
    vendor-oplus-hardware-cryptoeng-V1.0 \
    androidx.window.extensions \
    androidx.window.sidecar
# Keep the stock runtimes private to AIUnit, including its own libc++ and OpenCV.
LOCAL_PREBUILT_JNI_LIBS_arm64 := $(patsubst $(LOCAL_PATH)/%,%,$(wildcard $(LOCAL_PATH)/blobs/proprietary/system_ext/priv-app/AIUnit/lib/arm64/*.so))
include $(BUILD_PREBUILT)
endif
