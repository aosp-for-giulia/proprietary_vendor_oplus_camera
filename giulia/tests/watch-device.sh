#!/bin/bash
# Run while taking photos, opening Gallery and downloading editor modules.
set -eu
adb get-state >/dev/null
for package in com.oplus.camera com.oneplus.gallery com.oplus.aiunit com.oplus.appplatform; do
    adb shell pm path "$package" | grep '^package:'
done
adb shell 'while true; do
    date
    for package in com.oplus.camera com.oneplus.gallery com.oplus.aiunit; do
        pid=$(pidof "$package") || continue
        echo "$package $pid"
        dumpsys meminfo "$pid" | grep -E "Graphics:|TOTAL PSS:|GL mtrack|EGL mtrack"
    done
    sleep 5
done'
