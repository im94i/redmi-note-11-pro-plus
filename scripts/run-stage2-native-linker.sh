#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
for file in Image stage2-native-linker-ramdisk.gz tornado-system.img tornado-system_ext.img pissarro-vendor.img; do
    if [[ ! -s "$file" ]]; then
        printf 'Required test input missing: %s\n' "$file" >&2
        exit 2
    fi
done
sha256sum -c <<'SUMS'
2e6342385130bd10486959301e4fe2ff8fe008de148867c3e3348adb9a085ef1  tornado-system.img
fd256174b7179cf79558afb606f097b5562c54f611dd5a4c6ec830a78fa13f10  tornado-system_ext.img
54bd724aa908c39c0cd7b11ff1b8777752df05f0f9f19bdfeba48889656f7f83  pissarro-vendor.img
SUMS
export LD_LIBRARY_PATH="$PWD/qemu-root/usr/lib/x86_64-linux-gnu"
exec timeout 420 qemu-root/usr/bin/qemu-system-aarch64 \
    -L "$PWD/qemu-root/usr/share/qemu" -M virt -cpu max -m 1536 \
    -nographic -nic none -nodefaults -serial stdio -no-reboot \
    -kernel Image -initrd stage2-native-linker-ramdisk.gz \
    -append 'console=ttyAMA0 earlycon=pl011,0x9000000 loglevel=8 printk.devkmsg=on' \
    -drive file=tornado-system.img,format=raw,if=none,id=system,readonly=on \
    -drive file=pissarro-vendor.img,format=raw,if=none,id=vendor,readonly=on \
    -drive file=tornado-system_ext.img,format=raw,if=none,id=ext,readonly=on \
    -device nvme,id=ctl,serial=pissarro-lab \
    -device nvme-ns,drive=system,bus=ctl,nsid=1 \
    -device nvme-ns,drive=vendor,bus=ctl,nsid=2 \
    -device nvme-ns,drive=ext,bus=ctl,nsid=3
