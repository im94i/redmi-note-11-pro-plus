#!/bin/bash
# wait for build compare, add hashtree footer, rebuild vbmeta_system, verify, flash slot A only.
L=/home/monster/pissarro-port-lab
W=$L/work
cd $W/hwui-sys
log(){ echo "$(date +%T) $*"; }
for i in $(seq 1 60); do grep -q DONE-BUILD $W/hwui-patch-notes/build.log && break; sleep 5; done
grep -q DONE-BUILD $W/hwui-patch-notes/build.log || { log ABORT-BUILD-TIMEOUT; exit 1; }
grep -q 'PROBLEMS 0' $W/hwui-patch-notes/build.log || { log ABORT-PROBLEMS; tail -5 $W/hwui-patch-notes/build.log; exit 1; }
grep -q 'content-diff \[\]' $W/hwui-patch-notes/build.log || { log ABORT-CONTENTDIFF; exit 1; }
dump.erofs -s system-new.erofs 2>&1 | grep -q 'incompatible features: *lz4_0padding *$' || { log ABORT-FEATURES; exit 1; }
SZ=$(stat -c %s system-new.erofs); [ "$SZ" -le 931860480 ] || { log ABORT-TOO-BIG $SZ; exit 1; }
log "footer"
cp system-new.erofs system-new.img
PATH=/home/monster/Downloads/BSM1_tools/otatools/bin:$PATH avbtool add_hashtree_footer --image system-new.img --partition_size 949731328 --partition_name system --hash_algorithm sha256 --fec_num_roots 2 --algorithm NONE --prop com.android.build.system.os_version:17 --prop "com.android.build.system.fingerprint:Xiaomi/missi/missi:17/CP2A.260605.016/17OS4.0.261112.170204498.MTPEGL.S:user/release-keys" --prop com.android.build.system.security_patch:2026-10-01 > footer.log 2>&1 || { log ABORT-FOOTER; cat footer.log; exit 1; }
[ "$(stat -c %s system-new.img)" = 949731328 ] || { log ABORT-IMGSIZE; exit 1; }
python3 -I $W/hwui-patch-notes/mkvbmeta.py $W/rom-vb/vbmeta_system-rom.img system-new.img $W/resign-key.pem vbmeta_system-new.img || { log ABORT-VBMETA; exit 1; }
ln -sf system-new.img system.img
/home/monster/Downloads/BSM1_tools/otatools/bin/avbtool verify_image --image system-new.img 2>&1 | grep -q 'Successfully verified sha256 hashtree' || { log ABORT-VERIFY; exit 1; }
/home/monster/Downloads/BSM1_tools/otatools/bin/avbtool verify_image --image vbmeta_system-new.img --key $W/resign-key.pem 2>&1 | grep -q 'Successfully verified SHA256_RSA2048 vbmeta' || { log ABORT-VBVERIFY; exit 1; }
log "verified OK; flashing"
cd $L
if adb devices | grep -qw recovery; then adb reboot fastboot; else fastboot devices | grep -q fastboot || { log ABORT-NO-FASTBOOT; exit 1; }; fastboot reboot fastboot 2>&1 | tail -1; fi
for i in $(seq 1 40); do sleep 3; fastboot devices | grep -q fastboot && [ "$(fastboot getvar is-userspace 2>&1 | grep -o 'is-userspace: *[a-z]*' | awk '{print $2}')" = yes ] && break; done
[ "$(fastboot getvar is-userspace 2>&1 | grep -o 'is-userspace: *[a-z]*' | awk '{print $2}')" = yes ] || { log ABORT-NOT-FASTBOOTD; exit 1; }
SL=$(fastboot getvar current-slot 2>&1 | grep -o "current-slot: *[a-z]" | awk '{print $2}'); log "slot=$SL"
[ "$SL" = a ] || { log ABORT-SLOT; exit 1; }
fastboot snapshot-update cancel 2>&1 | tail -1
log "FLASH system_a"; fastboot flash system_a work/hwui-sys/system-new.img 2>&1 | tail -3; log "system_a rc=${PIPESTATUS[0]}"
log "FLASH vbmeta_system_a"; fastboot flash vbmeta_system_a work/hwui-sys/vbmeta_system-new.img 2>&1 | tail -2; log "vbmeta_system_a rc=${PIPESTATUS[0]}"
fastboot reboot 2>&1 | tail -1
for i in $(seq 1 60); do
  sleep 6
  adb devices | grep -qw device && { log "ADB-UP after $((i*6))s"; break; }
  fastboot devices | grep -q fastboot && { log "BACK-IN-FASTBOOT after $((i*6))s"; break; }
done
log "adb state: $(adb devices | tail -n +2 | tr '\n' ' ')"
