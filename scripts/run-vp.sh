#!/bin/bash
cd /home/monster/pissarro-port-lab/work
L=/home/monster/pissarro-port-lab; D=/home/monster/pissarro-port-lab/stock-board-audit/selinux-tornado-pissarro
cp $D/pissarro-extra.cil $D/pissarro-extra.cil.keep2
cp $D/pissarro-extra.strict.cil $D/pissarro-extra.cil
bash build-secilc-qemu.sh > build-secilc-qemu.out 2>&1
cp $D/pissarro-extra.cil.keep2 $D/pissarro-extra.cil
echo "policy size=$(stat -c %s sepolicy.android)" > vp.status
cp $L/pissarro-vendor.img $L/pissarro-vendor.patched.img
printf "u:object_r:vendor_configs_file:s0\\0" > vendor-patch/xattr.bin
debugfs -w $L/pissarro-vendor.patched.img -f - <<D2 > vp-debugfs.log 2>&1
rm /etc/selinux/vendor_property_contexts
write /home/monster/pissarro-port-lab/work/vendor-patch/vendor_property_contexts.patched /etc/selinux/vendor_property_contexts
sif /etc/selinux/vendor_property_contexts mode 0100644
sif /etc/selinux/vendor_property_contexts uid 0
sif /etc/selinux/vendor_property_contexts gid 0
ea_set -f /home/monster/pissarro-port-lab/work/vendor-patch/xattr.bin /etc/selinux/vendor_property_contexts security.selinux
D2
echo PATCHED >> vp.status
debugfs -R "ea_list /etc/selinux/vendor_property_contexts" $L/pissarro-vendor.patched.img >> vp.status 2>&1
debugfs -R "cat /etc/selinux/vendor_property_contexts" $L/pissarro-vendor.patched.img 2>/dev/null | cmp - vendor-patch/vendor_property_contexts.patched && echo CONTENT-OK >> vp.status
e2fsck -fn $L/pissarro-vendor.patched.img > vp-fsck.log 2>&1; echo FSCK-RC=$? >> vp.status
bash build-stage-init.vp.sh 420 > build-stage-init.vp.out 2>&1
cp qemu-stage.log qemu-stage-vp.log
echo VP-DONE >> vp.status
