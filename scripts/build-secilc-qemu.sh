#!/bin/bash
# Build the policy with Android's own secilc (tornado-secilc) inside QEMU, try loading it into the kernel, dump it as base64.
set -e
L=/home/monster/pissarro-port-lab
W=$L/work
D=$L/stock-board-audit/selinux-tornado-pissarro
LLVM=$L/mt6877-build/host-deps/llvm21/usr
T=$W/secilc-build
rm -rf $T && mkdir -p $T && cd $L
for p in bin/bootstrap/linker64 lib64/bootstrap/libc.so lib64/bootstrap/libm.so lib64/bootstrap/libdl.so; do
  dump.erofs --cat --path="/system/$p" tornado-system.img > "$T/${p##*/}"
done
LD_LIBRARY_PATH="$LLVM/lib/x86_64-linux-gnu:$LLVM/lib/llvm-21/lib" "$LLVM/bin/clang-21" --target=aarch64-linux-gnu -O2 -ffreestanding -fno-stack-protector -nostdlib -static --ld-path="$LLVM/bin/ld.lld-21" -o "$T/init" "$W/secilc-init.c"
{
  printf 'file /init %s/init 0755 0 0\ndir /dev 0755 0 0\nnod /dev/console 0600 0 0 c 5 1\ndir /selinux 0755 0 0\ndir /proc 0755 0 0\n' "$T"
  for p in /system /system/bin /system/bin/bootstrap /system/lib64 /system/lib64/bootstrap /cil; do printf 'dir %s 0755 0 0\n' "$p"; done
  printf 'file /system/bin/bootstrap/linker64 %s/linker64 0755 0 0\nfile /system/bin/secilc %s/tornado-secilc 0755 0 0\n' "$T" "$D"
  for f in libc.so libm.so libdl.so; do printf 'file /system/lib64/bootstrap/%s %s/%s 0644 0 0\n' "$f" "$T" "$f"; done
  for f in plat_sepolicy.cil plat-mapping.cil plat-compat.cil ext-system_ext_sepolicy.cil ext-31.0.cil plat-pub-mdnsd-probe.cil vendor-process-probe.cil pissarro-extra.cil; do
    printf 'file /cil/%s %s/%s 0644 0 0\n' "$f" "$D" "$f"
  done
} > $T/list
mt6877-build/out/usr/gen_init_cpio $T/list | gzip -1 -n > $T/init.gz
ls -l $T/init.gz > $W/secilc-qemu.status
LD_LIBRARY_PATH="$L/qemu-root/usr/lib/x86_64-linux-gnu" nice -n 19 timeout 400 qemu-root/usr/bin/qemu-system-aarch64 -L $L/qemu-root/usr/share/qemu -M virt -cpu max -m 1536 -nographic -nodefaults -no-reboot -serial stdio -kernel Image -initrd $T/init.gz -append 'console=ttyAMA0 rdinit=/init loglevel=4' > $W/secilc-qemu.log 2>&1 < /dev/null || true
python3 - <<'PY'
import re,base64
W="/home/monster/pissarro-port-lab/work"
t=open(W+"/secilc-qemu.log",errors="replace").read()
m=re.search(r"BEGIN-POLICY-B64\n(.*?)\nEND-POLICY-B64",t,re.S)
if m:
    b=base64.b64decode("".join(m.group(1).split()))
    open(W+"/sepolicy.android","wb").write(b)
    print("extracted",len(b))
else:
    print("no policy block")
PY
echo DONE >> $W/secilc-qemu.status
