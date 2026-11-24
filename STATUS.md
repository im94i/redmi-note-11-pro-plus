# Redmi Note 11 Pro+ (pissarro) - HyperOS 4 port: status

Last updated: 2026-11-25. ROM is NOT flashable yet. No write has been made to the phone.

## Done (all tested only in QEMU, not on the device)
- SELinux policy builds with Android secilc; kernel loads it; boot reaches Android init second stage.
- selinux/pissarro-extra.strict.cil: extra rules that add zero neverallow violations (strict build = 131, same as base).
- patches/vendor_property_contexts.patch: 6 property labels. 10 vendor props had no label; list in patches/unlabeled_props.txt.
- CI (.github/workflows/build-policy.yml) builds the test policy with Ubuntu secilc.

## Known leftovers
- ro.lmk.extra_*, ro.telephony.sim.count, ro.rom.zone: system-owned types, need a system-side change when assembling the ROM.
- vendor.xiaomi.hardware.misys.common.IMiSysImpl/default missing from vendor VINTF (HAL/service absent, not a policy issue).
- keymaster/KeyMint/TEE: cannot be tested without the device.
- QEMU artifacts (not real bugs): /data missing (vdc checkpoint), tmpfs /dev, rootfs mkdir /cust, sysfs hystart node.

## Phone bring-up (blocked)
- LK crashes on boot images without AVB even when unlocked. Hypothesis (unconfirmed): flash vbmeta with verification disabled.
- No verified backup of slot A: fastboot fetch unsupported, no root. Phone runs V816.0.18.0.TKTMIXM; neither the lab images nor OS1.0.17.0 fastboot images match its vbmeta digest.
- Need the exact V816.0.18.0.TKTMIXM package (or a root/recovery dump) before any flash. Never touch slot B.

## Rebuild
- scripts/build-secilc-qemu.sh, scripts/build-stage-init.sh, scripts/run-strict.sh, scripts/run-vp.sh (paths assume ~/pissarro-port-lab on MONSTER).
