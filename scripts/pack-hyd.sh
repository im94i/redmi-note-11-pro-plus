#!/bin/bash
set -e
cd /home/monster/pissarro-port-lab/work
M=/home/monster/Downloads/BSM1_tools/otatools/bin/mkbootimg
A=/home/monster/Downloads/BSM1_tools/otatools/bin/avbtool
S=kcmp/stock-unp
KI=../kernel-src/out-hydrogen/arch/arm64/boot/Image.gz
file $S/kernel | cut -c1-120
$M --header_version 2 --os_version 12.0.0 --os_patch_level 2025-03 --kernel $KI --ramdisk $S/ramdisk --dtb $S/dtb \
  --pagesize 0x00000800 --base 0x00000000 --kernel_offset 0x40080000 --ramdisk_offset 0x51100000 --second_offset 0x00000000 \
  --tags_offset 0x47c80000 --dtb_offset 0x0000000047c80000 --board '' \
  --cmdline 'bootopt=64S3,32N2,64N2 buildvariant=user' -o resigned-boot-hyd.img
echo packed $(stat -c %s resigned-boot-hyd.img) stock-payload 35037184
/home/monster/Downloads/BSM1_tools/otatools/bin/unpack_bootimg --boot_img resigned-boot-hyd.img --out kcmp/hyd-unp | grep -E "kernel_size|ramdisk size|dtb size|load address|command line"
cmp kcmp/hyd-unp/ramdisk $S/ramdisk && cmp kcmp/hyd-unp/dtb $S/dtb && echo RAMDISK-DTB-SAME-AS-STOCK
$A add_hash_footer --image resigned-boot-hyd.img --partition_size 134217728 --partition_name boot --algorithm SHA256_RSA2048 --key resign-key.pem --rollback_index 0 --prop com.android.build.boot.fingerprint:Redmi/vnd_pissarro/pissarro:12/SP1A.210812.016/V816.0.18.0.TKTMIXM:user/release-keys --prop com.android.build.boot.os_version:12 --prop com.android.build.boot.security_patch:2025-03-01
$A verify_image --image resigned-boot-hyd.img --key resign-key.pem 2>&1 | tail -1
cd chk; ln -sf ../resigned-boot-hyd.img boot.img; $A verify_image --image vbmeta.img --follow_chain_partitions --expected_chain_partition boot:3:../resign-pk.bin 2>&1 | grep "boot:"
cd ..; stat -c %s resigned-boot-hyd.img; sha256sum resigned-boot-hyd.img | cut -c1-12
