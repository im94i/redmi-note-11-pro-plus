#!/bin/bash
# Rebuild donor 4.0.6.0 system erofs with libhwui.so guard patch (cbz x0 -> ret at SmoothCorner::drawSmoothCorner entry).
# Runs everything inside ONE fakeroot session so ownership/xattrs (selinux) are preserved.
set -e
L=/home/monster/pissarro-port-lab
W=$L/work/hwui-sys
mkdir -p $W
cd $W
cat > $W/inner.sh <<'EOF'
set -e
L=/home/monster/pissarro-port-lab
W=$L/work/hwui-sys
cd $W
rm -rf root root2
mkdir root
echo "[$(date +%T)] extract"
fsck.erofs --extract=root --xattrs --preserve $L/donor-4060/tornado-system.img > extract.log 2>&1 || { tail -5 extract.log; exit 1; }
echo "[$(date +%T)] patch"
python3 -I $L/work/hwui-patch-notes/patch.py root/system/lib64/libhwui.so
python3 -I -c "p='root/system/etc/init/netd.rc'; d=open(p,'rb').read(); a=b'reboot_on_failure reboot,netd1shot-fail'; assert d.count(a)==1; open(p,'wb').write(d.replace(a,b'#eboot_on_failure reboot,netd1shot-fail')); print('netd.rc patched')"
echo "[$(date +%T)] mkfs"
rm -f system-new.erofs
mkfs.erofs -zlz4hc,12 -T1230768000 --ovlfs-strip=1 system-new.erofs root > mkfs.log 2>&1 || { tail -5 mkfs.log; exit 1; }
ls -l system-new.erofs
echo "[$(date +%T)] fsck new"
fsck.erofs system-new.erofs 2>&1 | tail -2
echo "[$(date +%T)] extract new + compare"
mkdir root2
fsck.erofs --extract=root2 --xattrs --preserve system-new.erofs > extract2.log 2>&1
python3 -I $L/work/hwui-patch-notes/compare.py root root2
echo "[$(date +%T)] DONE-BUILD"
EOF
fakeroot bash $W/inner.sh
