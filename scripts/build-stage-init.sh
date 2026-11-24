#!/bin/bash
# Build ramdisk with the new tmpfs-/dev test init + Android-built policy, run QEMU, summarize.
L=/home/monster/pissarro-port-lab
W=$L/work
LLVM=$L/mt6877-build/host-deps/llvm21/usr
RUN=${1:-300}
cd $L
LD_LIBRARY_PATH="$LLVM/lib/x86_64-linux-gnu:$LLVM/lib/llvm-21/lib" "$LLVM/bin/clang-21" --target=aarch64-linux-gnu -O2 -ffreestanding -fno-stack-protector -nostdlib -static --ld-path="$LLVM/bin/ld.lld-21" -o $W/stage-init $W/stage-init.c || { echo "BUILD FAILED" > $W/stage-init.status; exit 1; }
rm -rf $W/rd4 && mkdir $W/rd4 && cd $W/rd4
zcat $L/stage2-native-linker-ramdisk.gz | cpio -idm 2>/dev/null; chmod -R u+rwX .
rm -f init sepolicy; cp $W/stage-init init; chmod 755 init
cp $W/sepolicy.android sepolicy; chmod 400 sepolicy
mkdir -p devtmp
find . | cpio -o -H newc --owner root:root 2>/dev/null | gzip -1 > $W/ramdisk-stage.gz
cd $L
echo "RUNNING" > $W/stage-init.status
LD_LIBRARY_PATH="$L/qemu-root/usr/lib/x86_64-linux-gnu" timeout $RUN qemu-root/usr/bin/qemu-system-aarch64 -L $L/qemu-root/usr/share/qemu -M virt -cpu max -m 1536 -nographic -nic none -nodefaults -serial stdio -no-reboot -kernel Image -initrd $W/ramdisk-stage.gz -append 'console=ttyAMA0 earlycon=pl011,0x9000000 loglevel=8 printk.devkmsg=on' -drive file=tornado-system.img,format=raw,if=none,id=system,readonly=on -drive file=pissarro-vendor.img,format=raw,if=none,id=vendor,readonly=on -drive file=tornado-system_ext.img,format=raw,if=none,id=ext,readonly=on -device nvme,id=ctl,serial=pissarro-lab -device nvme-ns,drive=system,bus=ctl,nsid=1 -device nvme-ns,drive=vendor,bus=ctl,nsid=2 -device nvme-ns,drive=ext,bus=ctl,nsid=3 > $W/qemu-stage.log 2>&1 < /dev/null
echo DONE > $W/stage-init.status
