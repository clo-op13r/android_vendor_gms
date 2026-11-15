# vendor_gms

## Basic usage

- If you just wanna use this repository, then you just need to include `products/gms.mk`
- This is as simple as: `$(call inherit-product-if-exists, vendor/gms/products/gms.mk)`

## Advanced usage

### Initial setup
- Install `xmlstarlet`
  - `sudo apt install xmlstarlet`, `sudo pacman -S xmlstarlet`, etc. depending on your distribution.
- Install `apktool`, make sure its available in PATH
  - https://ibotpeaches.github.io/Apktool/install/
  - Install it from upstream, **not** from your distribution's package manager. Distro packages lag badly
    (Debian/Ubuntu still ship 2.7.0), and anything older than 2.9 cannot parse the `resources.arsc` of
    recent platform releases. It fails with `Could not decode arsc file` /
    `Expected: 0x00000008, got: 0x...` on every overlay.
  - Run `apktool if framework-res.apk` to install framework for apktool this is necessary for proper extracting
    (generally found in /system/framework/)
  - Install the framework from the **same dump you are extracting**. A mismatched framework still decodes
    without error but silently resolves framework resource IDs to the wrong names — e.g. with an Android 13
    framework, `modifierState="META"` decodes as `notificationHeaderStyle="0x10000"` and
    `@android:color/accent_device_default_light` decodes as `@android:color/car_green_100`.

### Extracting / updating extracted overlays

Basically the same as regular extract-files

```sh
./extract-files.sh /path/to/a/dump
```

### Removing certain overlays

- If certain overlays are not required, you can simply add them to `exclude-tag.txt`, those will be removed from the extracted overlays.

### Miscellaneous information

- The main changes here are the addition of `apktool` and `xmlstarlet`, to allow us to extract the necessary overlays from some RROs.
- Since the process does take a while, to speed it up, all extraction is done in the background. This might not be suitable for weaker systems if there is a very high number of overlays to be extracted.
