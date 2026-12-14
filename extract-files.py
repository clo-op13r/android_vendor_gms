#!/usr/bin/env -S PYTHONPATH=../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2026 The PenguinOS Project
# SPDX-License-Identifier: Apache-2.0
#

import os
import re
import shutil
import subprocess
import sys
import tempfile

from extract_utils.main import ExtractUtils
from extract_utils.module import ExtractUtilsModule

MY_DIR = os.path.dirname(os.path.abspath(__file__))
VENDOR_DIR = os.path.join(MY_DIR, 'common')
OVERLAY_DIR = os.path.join(VENDOR_DIR, 'proprietary', 'product', 'overlay')

module = ExtractUtilsModule(
    'common',
    'gms',
    device_rel_path='vendor/gms',
    check_elf=False,
)


def framework_res():
    src = next((a for a in sys.argv[1:] if not a.startswith('-')), None)
    if src is None:
        return None
    for p in ('system/framework', 'system/system/framework'):
        apk = os.path.join(src, p, 'framework-res.apk')
        if os.path.isfile(apk):
            return apk
    return None


def fix_overlay_xml(folder, tags):
    res = os.path.join(folder, 'res')
    for root, dirs, files in os.walk(res, topdown=False):
        for name in dirs + files:
            if '$' in name:
                os.rename(os.path.join(root, name), os.path.join(root, name.replace('$', '')))
    for root, _, files in os.walk(res):
        rel = os.path.relpath(root, res)
        for name in files:
            if not name.endswith('.xml'):
                continue
            path = os.path.join(root, name)
            with open(path) as f:
                text = f.read()
            text = re.sub(r'(@[^/"]*/)\$', r'\1', text)
            if not (rel == 'raw' or rel.startswith('drawable') or rel == 'xml'):
                for tag in tags:
                    kind, node = tag.split(':', 1)
                    subprocess.run(['xmlstarlet', 'ed', '-L', '-d',
                                    f"/resources/{kind}[@name='{node}']", path], check=False)
                with open(path) as f:
                    text = f.read()
                text = re.sub(r'(@[^/"]*/)\$', r'\1', text)
                text = text.replace('?android:^attr-private', '@*android:attr')
                text = text.replace('@android:color', '@*android:color')
                text = text.replace('^attr-private', 'attr')
            with open(path, 'w') as f:
                f.write(text)
            if not (rel == 'raw' or rel.startswith('drawable') or rel == 'xml'):
                out = subprocess.run(['xmlstarlet', 'fo', '-s', '4', path],
                                     capture_output=True, text=True)
                if out.returncode == 0:
                    with open(path, 'w') as f:
                        f.write(out.stdout)


def decode_overlays():
    apks = sorted(a for a in os.listdir(OVERLAY_DIR) if a.endswith('.apk')) \
        if os.path.isdir(OVERLAY_DIR) else []
    if not apks:
        return
    fw = framework_res()
    if fw is None:
        sys.exit('framework-res.apk not found in the dump, cannot decode overlays')
    with open(os.path.join(MY_DIR, 'exclude-tag.txt')) as f:
        tags = [l.strip() for l in f if l.strip()]
    with open(os.path.join(MY_DIR, 'overlay-template.txt')) as f:
        template = f.read()
    fwdir = tempfile.mkdtemp(prefix='gms-apktool-')
    try:
        subprocess.run(['apktool', 'if', '-p', fwdir, fw], check=True,
                       stdout=subprocess.DEVNULL)
        for apk in apks:
            name = apk[:-4]
            folder = os.path.join(OVERLAY_DIR, name)
            print(f'Decoding overlay {name}')
            subprocess.run(['apktool', 'd', '-q', '-f', '-p', fwdir,
                            os.path.join(OVERLAY_DIR, apk), '-o', folder], check=True)
            os.remove(os.path.join(OVERLAY_DIR, apk))
            for extra in ('apktool.yml', 'original', 'unknown',
                          os.path.join('res', 'values', 'public.xml')):
                p = os.path.join(folder, extra)
                if os.path.isdir(p):
                    shutil.rmtree(p)
                elif os.path.exists(p):
                    os.remove(p)
            for root, _, files in os.walk(folder):
                for fn in files:
                    if fn == 'default_wallpaper.png':
                        os.remove(os.path.join(root, fn))
            manifest = os.path.join(folder, 'AndroidManifest.xml')
            with open(manifest) as f:
                text = f.read()
            with open(manifest, 'w') as f:
                f.write(text.replace('extractNativeLibs="false"', 'extractNativeLibs="true"'))
            with open(os.path.join(folder, 'Android.bp'), 'w') as f:
                f.write(template.replace('dummy', name))
            fix_overlay_xml(folder, tags)
    finally:
        shutil.rmtree(fwdir, ignore_errors=True)


def overlay_names():
    if not os.path.isdir(OVERLAY_DIR):
        return []
    return sorted(d for d in os.listdir(OVERLAY_DIR)
                  if os.path.isfile(os.path.join(OVERLAY_DIR, d, 'Android.bp')))


def fix_makefiles():
    names = overlay_names()

    bp = os.path.join(VENDOR_DIR, 'Android.bp')
    with open(bp) as f:
        text = f.read()
    blocks = re.split(r'(?m)^(?=\w+ \{$)', text)
    text = ''.join(b for b in blocks if 'apk: "proprietary/product/overlay/' not in b)
    with open(bp, 'w') as f:
        f.write(text)

    mk = os.path.join(VENDOR_DIR, 'common-vendor.mk')
    with open(mk) as f:
        lines = f.read().split('\n')
    lines = [l for l in lines
             if 'proprietary/product/overlay/' not in l
             and l.strip().rstrip('\\').strip() not in names]
    text = '\n'.join(lines).rstrip('\n')
    text = re.sub(r' \\\n(\n|$)', r'\n\1', text)
    with open(mk, 'w') as f:
        f.write(text + '\n\ninclude vendor/gms/common/overlays.mk\n')

    with open(os.path.join(VENDOR_DIR, 'overlays.mk'), 'w') as f:
        f.write('PRODUCT_PACKAGES += \\\n' + ''.join(f'    {n} \\\n' for n in names))


if __name__ == '__main__':
    utils = ExtractUtils.device(module)
    utils.run()
    decode_overlays()
    fix_makefiles()
