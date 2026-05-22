# samsung-debrand-boot

Remove the orange "bootloader unlocked" boot warning on Samsung Exynos devices with an unlocked bootloader.

Works on any Samsung Exynos phone (S21, S22, A-series, Note...) where the BL firmware ships a `up_param.bin.lz4` inside `BL_*.tar.md5`.

Tested on **SM-G991B** (Galaxy S21 Exynos, firmware HZC2, Android 15).

## What it does

Replaces five boot-warning JPGs inside `up_param.bin` (the Samsung bootloader's boot-screen image archive) with black images of the same dimensions:

- `svb_orange.jpg` - the orange verified boot state warning
- `warning_svb.jpg`
- `warning.jpg`
- `booting_warning.jpg`
- `device_unlock.jpg` - shown when unlock state changes

Repacks with the same lz4 frame parameters Samsung uses (1MB max block, block-independent, content-size and content-checksum enabled - matches the stock `04 22 4d 18 6c 60` magic).

**Knox is still tripped** (eFuse hardware). This only hides the cosmetic boot screen. Samsung Pay / Wallet / Secure Folder remain broken.

## Requirements

```
pip install lz4 Pillow
```

Plus Odin to flash on Windows (Samsung tool, not on PyPI).

## Usage

1. Download the stock firmware for your exact model + region from samfw.com / samfrew / Frija, extract the zip, you get four `.tar.md5` files. Keep all of them - the original `BL_*.tar.md5` is your recovery path if something goes wrong.

2. Run the script on the BL file:

   ```
   python remove_boot_warning.py BL_G991BXXSJHZC2_*.tar.md5
   ```

   Output: `BL_modded.tar.md5` next to the input.

3. Reboot phone to download mode: `adb reboot download` (or Vol+Vol- + USB while off).

4. Open Odin as Administrator. Reset.

5. Load **BL_modded.tar.md5** in the **BL** slot only. Leave AP / CP / CSC empty.

6. Options: `Auto Reboot` + `F. Reset Time`. Nothing else.

7. Start. ~2 seconds, PASS, phone reboots clean.

## Recovery

If the phone bootloops or doesn't boot: put it back in download mode (the bootloader survives even if it doesn't boot Android - Vol+Vol- + USB while powered off still works), open Odin, flash the **original** stock `BL_*.tar.md5` to the BL slot. You're back to where you started.

## Why this works

Samsung's boot warning is rendered by `sboot.bin` reading JPGs from `up_param.bin`. The JPGs are still loaded and displayed, but they're now black - so the screen flashes black for ~5s instead of orange. Same boot duration, no visible warning.

The bootloader itself (`sboot.bin`, `ldfw`, `tzsw`, etc.) is unchanged. We only flash a modified `up_param.bin.lz4`.

## Limitations

- **Exynos only**. Snapdragon variants don't ship `up_param.bin` and the boot warning is rendered differently.
- Won't pass Play Integrity STRONG by itself - bootloader is still unlocked (`ro.boot.verifiedbootstate=orange`). For that you need a re-locked bootloader, which requires stock firmware everywhere and no Knox trip (not possible once tripped).
- Firmware-version-specific recovery: if you ever flash a newer BL on top, this mod is overwritten - re-run the script on the new BL.

## License

MIT. Use at your own risk - bootloader flashes can brick if interrupted or if you have the wrong firmware.
