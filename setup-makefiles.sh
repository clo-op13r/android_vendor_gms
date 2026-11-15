#!/bin/bash
#
# Copyright (C) 2016 The CyanogenMod Project
# Copyright (C) 2017-2020 The LineageOS Project
#
# SPDX-License-Identifier: Apache-2.0
#

set -e

DEVICE=common
VENDOR=gms

# Load extract_utils and do some sanity checks
MY_DIR="${BASH_SOURCE%/*}"
if [[ ! -d "${MY_DIR}" ]]; then MY_DIR="${PWD}"; fi

ANDROID_ROOT="${MY_DIR}/../.."

HELPER="${ANDROID_ROOT}/tools/extract-utils/extract_utils.sh"
if [ ! -f "${HELPER}" ]; then
    echo "Unable to find helper script at ${HELPER}"
    exit 1
fi
source "${HELPER}"

# Initialize the helper
setup_vendor "${DEVICE}" "${VENDOR}" "${ANDROID_ROOT}" true

# Warning headers and guards
write_headers "arm64"
sed -i 's|TARGET_DEVICE|TARGET_ARCH|g' "${ANDROIDMK}"
sed -i 's|vendor/gms/|vendor/gms/common|g' "${PRODUCTMK}"
sed -i 's|device/gms//setup-makefiles.sh|vendor/gms/setup-makefiles.sh|g' "${ANDROIDBP}" "${ANDROIDMK}" "${BOARDMK}" "${PRODUCTMK}"

write_makefiles "${MY_DIR}/proprietary-files.txt" true

# Drop generated prebuilts for product/overlay APKs; blob_fixup decompiles them away, so they are built from source via overlays.mk
awk '
    /^android_app_import \{$/ { block = $0 "\n"; in_block = 1; next }
    in_block {
        block = block $0 "\n"
        if ($0 ~ /^\}$/) {
            if (block !~ /apk: "proprietary\/product\/overlay\//) printf "%s", block
            in_block = 0
        }
        next
    }
    { print }
' "${ANDROIDBP}" > "${ANDROIDBP}.tmp" && mv "${ANDROIDBP}.tmp" "${ANDROIDBP}"

# Finish
write_footers

# Overlays
echo -e "\ninclude vendor/gms/common/overlays.mk" >> $PRODUCTMK
