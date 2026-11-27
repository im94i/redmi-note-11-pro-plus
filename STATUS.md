# Redmi Note 11 Pro+ (pissarro) - HyperOS 4 port: status

Last updated: 2026-11-26. ROM is NOT flashable yet. One vbmeta_a write was made (disable-flags experiment) and fully restored; see Phone bring-up.

## Done (all tested only in QEMU, not on the device)
- SELinux policy builds with Android secilc; kernel loads it; boot reaches Android init second stage.
- selinux/pissarro-extra.strict.cil: extra rules that add zero neverallow violations (strict build = 131, same as base).
- patches/vendor_property_contexts.patch: 10 property labels (tested in QEMU: default_prop set denial gone).
- CI (.github/workflows/build-policy.yml) builds the test policy with Ubuntu secilc.

## Known leftovers
- vendor.xiaomi.hardware.misys.common.IMiSysImpl/default missing from vendor VINTF (HAL/service absent, not a policy issue).
- keymaster/KeyMint/TEE: cannot be tested without the device.
- QEMU artifacts (not real bugs): /data missing (vdc checkpoint), tmpfs /dev, rootfs mkdir /cust, sysfs hystart node.

## Findings on remaining log noise
- IMiSysImpl (AIDL, vendor.xiaomi.hardware.misys.common): stock vendor only has misys HIDL 1.0-4.0 services. hypsys_ssi kept running after the failed lookup and registered IHypSsi/IHypSsiIntl, so the dependency looks optional (not proven on device).
- Donor product partition is missing from the lab (only the stock Android 13 pissarro-product.img exists). QEMU shows /product absent and group product_hyperengine undecodable. The real ROM needs the donor product.img; apps, overlays and settings cannot be judged without it.

## QEMU boot limits (investigated 2026-11-25)
- Donor product + mi_ext (extracted from the official OS4.0.6.0 OTA with scripts/extract-donor-product.py) mount fine; product/mi_ext init rc files parse; no new avc denials.
- mi_ext must be mounted at /mnt/vendor/mi_ext (donor init looks there).
- With a blank ext4 /data the boot still stalls at "vdc checkpoint prepareCheckpoint": vold waits for IBootControl, and vendor.boot-hal-1-2 exits with status 1 in a loop. Faking /misc (8MB disk + /dev/block/by-name/misc) did not fix it; the HAL also uses UFS (/dev/ufs-bsg0), which QEMU lacks. Real reason not visible (no logd).
- keymaster@4.0 is also missing in QEMU (TEE). zygote/system_server are therefore NOT reached in QEMU; apps, settings and freeform windows remain untested.

## Phone bring-up (blocked)
- LK crashes on boot images without AVB even when unlocked. Hypothesis (unconfirmed): flash vbmeta with verification disabled.
- No verified backup of slot A: fastboot fetch unsupported, no root. Phone runs V816.0.18.0.TKTMIXM; neither the lab images nor OS1.0.17.0 fastboot images match its vbmeta digest.
- Need the exact V816.0.18.0.TKTMIXM package (or a root/recovery dump) before any flash. Never touch slot B.

## Rebuild
- scripts/build-secilc-qemu.sh, scripts/build-stage-init.sh, scripts/run-strict.sh, scripts/run-vp.sh (paths assume ~/pissarro-port-lab on MONSTER).

## Phone bring-up findings (2026-11-25)
- Phone runs OS1.0.18.0.TKTMIXM (internal V816.0.18.0). ro.boot.vbmeta.digest = sha256(vbmeta + boot footer vbmeta + vbmeta_system + vbmeta_vendor) of the official images (total 9856 bytes = ro.boot.vbmeta.size). The official images are a verified restore source for slot A. Never touch slot B.
- Experiment: vbmeta_a flashed with --disable-verity --disable-verification (stock boot untouched) -> reboot loop, ro.boot.bootreason=lk_crash. Restoring the official vbmeta_a (no flags) recovered the phone (orange, enforcing, same digest).
- Conclusion: disabling verification does not avoid the LK crash, it triggers it. Earlier results agree: AVB-less/modified boot images -> lk_crash, and `fastboot boot` of the stock boot fails. LK appears to crash on any non-clean AVB path.
- Untested: vbmeta chain re-signed with a test key; BROM-level route (mtkclient). Each phone experiment needs explicit approval.

## AVB / LK results (2026-11-25, later)
- `--disable-verity` alone boots fine (veritymode=disabled). `--disable-verification` is what triggers the LK crash.
- Stock chain key sha1 b2a02f1e... is Xiaomi's (not the AOSP test key), so we cannot re-sign with it.
- Offline-built chain (scripts/build-resigned.py): stock vbmeta with the vbmeta signing key + boot chain key swapped for our own RSA2048 key; vbmeta_system/vendor keep the Xiaomi key. avbtool verifies it.
- Flashed on slot A (resigned vbmeta + stock boot payload re-footered with our key): boots normally, orange, enforcing. LK accepts a chain signed with our key.
- Flashed the same vbmeta + 6.6.89 usb-storage by-name boot: Redmi logo then reboot loop, no USB enumeration, no ADB. So LK hands over to the kernel; the kernel (or its ramdisk/dtb) dies early. No pstore/last_kmsg available (no root).
- Restore of boot_a + vbmeta_a (official images, work/phone-restore5.sh) verified: orange, enforcing, digest 64333622...
- Next: bisect with stock dtb+ramdisk 6.6.89 image, then early-console options.

## Kernel bring-up findings (2026-11-25, evening)
- Stock kernel is 4.14.186 (MediaTek vendor tree, CONFIG_MACH_MT6877, 223 CONFIG_MTK*), not GKI. Our 6.6.89 GKI has 14 CONFIG_MTK*, no COMMON_CLK_MT6877/PINCTRL_MT6877, no SERIAL_8250_MT6577. Stock DTB is written for the vendor 4.14 bindings.
- Three kernel boot tests (6.6.89 with our ramdisk/dtb, with stock dtb+ramdisk, with ramoops cmdline) all show Redmi logo then reboot loop. After each, stock Android records an AEE entry /data/vendor/aee_exp/db.fatal.NN.HWT (HWT = hardware watchdog timeout). Reboot reason: the AP watchdog expired, i.e. the kernel hung or never kicked the WDT. No kernel log recovered.
- /data/vendor/aee_exp is world-readable via `adb exec-out cat` (not `adb pull`); the .dbg files are obfuscated/high entropy and need MTK's AEE decoder.
- Stock cmdline reserves ramoops at 0x48090000 size 0xe0000 (console 0x40000); AEE copies it as SYS_PSTORE_RAW inside the .dbg. Stock DTB UART0 is serial@11002000 (earlycon needs a serial cable to be useful).
- Phone restored to stock after each test (work/phone-restore5.sh): orange, enforcing, digest 64333622...
- Open: decode the .dbg (SYS_PSTORE_RAW) to read the 6.6 kernel's ramoops console; check whether mainline mtk_wdt binds the vendor DTB's toprgu node (likely not: WDT never kicked => HWT even if the kernel runs).

## Kernel strategy analysis (2026-11-25, evening)
- AOSP compatibility matrix: Android 17 supports GKI 5.10 (only before QPR1), 5.15, 6.1, 6.6, 6.12, 6.18. 4.14 is not listed anywhere.
- Phone vendor manifest: target-level 5 (Android 11 FCM). Donor HyperOS 4 system ships framework matrices only for levels 7, 8, 202404, 202504, 202604 (no 5/6). Level 7 matrix asks kernel 5.10.107+/5.15.41+.
- Config gap of stock 4.14.186 vs unconditional level-7 (5.10) requirements: 267 required, 20 mismatches, of which about 9 are only 'want n / absent' or compiler flags. Real gaps: NET_ACT_BPF, NET_ACT_POLICE, NET_CLS_MATCHALL, NET_SCH_TBF, RD_LZ4, SONY_FF, HID_PLAYSTATION, PLAYSTATION_FF, TRACE_GPU_MEM, STACKPROTECTOR(_STRONG). Script: scripts/kcfg-gap.py.
- Caveat: config check only; says nothing about BPF program loading, cgroup/memory behaviour or HAL compat. VINTF mismatch is normally an OTA/VTS issue, not a boot blocker (not verified on this device).
- Two real paths: (A) keep stock 4.14 vendor kernel, rebuild with the ~10 missing configs, boot Android 17 userspace against it (unsupported, needs test); (B) port 6.6 GKI with MT6877 platform drivers (large).

## 4.14 kernel bring-up (2026-11-26)
- Own-key AVB chain + our own built 4.14 kernels: Xiaomi OSS 4.14.186 built on MONSTER (clang 14.0.6, GNU binutils, no LTO/CFI) with stock .config differs by only 20 options, but HANGS at the Redmi logo (no HWT reboot, no ADB). Cause unknown (compiler 14 vs stock clang 11.0.1/LLD is the main suspect).
- Hydrogen 4.14.357 (android16-qpr2 community tree) built with the phone's /proc/config.gz as base BOOTS the stock HyperOS userspace: `4.14.357-Hydrogen`, boot_completed after ~50 s, orange, enforcing. Second build with USERFAULTFD, NET_ACT_BPF, NET_ACT_POLICE, NET_CLS_MATCHALL, NET_SCH_TBF, IP_NF_MATCH_RPFILTER, RD_LZ4, BUG_ON_DATA_CORRUPTION also boots (/proc/sys/vm/unprivileged_userfaultfd present). Hardware functions (wifi, modem, charging) were not tested yet.
- Hydrogen build recipe: copy phone stock.config to out/.config, olddefconfig, then disable: LTO/CFI/THINLTO, PANIC_ON_OOPS, MTK_SCHED_TRACERS (cgroup->id missing), MTK_TASK_TURBO (same), FAULT_INJECTION (clang14 error in lib/fault-inject.c), MTK_COMBO_GPS (undefined conninfra symbols), MTK_PERF_TRACKER, MTK_RESYM (undefined tracepoints); set CONFIG_MTK_SOC="mt6877". Source patch: kernel/cgroup/cpuset.c parameter cgroup_id renamed gid (it shadowed the cgroup_id() function). Same make flags as build-cmd.txt (clang14 + GNU ld + Node openssl headers). Boot image packed by pack-hyd.sh (stock ramdisk and dtb, our-key AVB footer).
- Phone flow: phone-step11.sh / phone-step12.sh write boot_a + resigned vbmeta_a; restore with phone-restore5.sh. Slot B never touched.

## ROM prep findings (2026-11-26)
- super layout from the stock OTA payload manifest: one group `main` of 9,122,611,200 bytes with system, system_ext, product, vendor, mi_ext (stock sum 8.68 GB; no odm/dlkm). Donor group has odm, odm_dlkm, system_dlkm, vendor_dlkm, mi_product too (9.65 GB).
- Donor system+system_ext+product+mi_ext plus stock vendor = 8.60 GB, so it fits, but mi_ext (1.13 GB vs 0.28 MB) and system_ext (1.04 GB vs 0.74 GB) are bigger than stock partitions: logical partitions must be resized. Plan: fastbootd delete/create/flash of the _a logical partitions only; no full super image (that would rewrite slot B metadata).
- checkvintf (static): FAIL. No framework matrix for target level 5 (donor ships 7, 8, 202404, 202504, 202604) and the device matrix wants VNDK 31, which Android 17 does not ship. Expected not to block boot (OTA/VTS check), not proven. hwservicemanager still exists in the donor system, so vendor HIDL HALs can run in principle.
- Still untested: keymaster/TEE with the real device, vbmeta_system re-sign for the donor images, recovery fastbootd support, apps/settings.
- scripts: payload-dpm.py reads the super group/partition sizes from a payload header.

## ROM flash attempts and diagnostics (2026-11-26)
Donor HyperOS 4 (Android 17) system/system_ext/product/mi_ext flashed to slot A four times with the Hydrogen 4.14.357 kernel and our own-key AVB chain; none boots. Each time stock A13 was restored (digest 64333622...).
1. Normal ramdisk: back to bootloader fastboot after ~20 s, no AEE/HWT entry.
2. `init_fatal_reboot_target=recovery`: reboot loop, no USB device ever appears.
3. Recovery-root ramdisk (`ro.debuggable=1`, adb root) + same cmdline: same loop, no USB at all (watched ~60 s).
4. As 3 but vbmeta flags=3 (verity/verification disabled): same loop, no USB for >2.5 min. AVB is therefore NOT the cause.
- The recovery-root image works on the stock system: `adb reboot recovery` gives uid=0, `/proc/last_kmsg` and dmesg readable, `/sys/fs/pstore` empty (no crash).
- With the ROM the phone resets before any USB gadget comes up, so no log is obtainable this way.
- Restore note: with a flags=3 vbmeta in vbmeta_a, fastbootd does not come up; from bootloader first flash `work/rom-vb/vbmeta-rom.img` to vbmeta_a, then run `work/phone-rom-restore.sh` (wrapper: `work/restore-bl.sh`).
- Next ideas: read last_kmsg by entering recovery manually after a failed ROM boot; raw ramoops; try ROM system with the stock ramdisk; QEMU boot of the system images.

## Android 17 userspace reaches system_server (2026-11-26, evening)
Slot A only. Boot animation shows, SurfaceFlinger runs, netd is stable, system_server starts; the Watchdog then kills it every ~2 min ("Blocked in handler on main thread for 68s"), so the phone stays on the boot animation.
- Composer bridge (`bridge/src/hwc3bridge.cpp`): AIDL composer3 service that calls the vendor HWC2 (hwcomposer.mt6877.so). It replaces `/vendor/bin/hw/android.hardware.graphics.composer@2.3-service` (same label and rc) plus a VINTF fragment. The first crash was a vtable slot mismatch: the generated AIDL objects and the bridge must be built with the same include set (HAS_BINDER_SHELL_COMMAND comes from include_platform).
- SurfaceFlinger abort "No matching frame rate modes ..." came from the vendor HWC rejecting display attribute 7 (CONFIG_GROUP) with BAD_CONFIG; the bridge now answers 0 for it without calling the vendor.
- netd abort loop: kernel is 4.14.357-Hydrogen, no BTF and no cgroup getsockopt hook, so `getsockoptTest()` in libnetd_updatable aborts. `/vendor/bin/netd_nobpf` is a copy of netd with the `bl libnetd_updatable_init` at vaddr 0x67eb8 replaced by `mov w0, wzr`; a vendor rc (`on init: mount none /vendor/bin/netd_nobpf /system/bin/netd bind`) puts it over the system path. `override` of the netd service in a vendor rc was not honoured by init. system EROFS is compressed, so a byte patch in place is not possible.
- Logging: ram-console only keeps the last ~256 KB; a timed panic in the kernel cmdline preserves it. In Android the debug logcat service must not use toolbox commands (grep/tail cannot read init's pipes under SELinux); use shell builtins. Once the ROM boots, `adb logcat -b all -d` works as the shell user (adb state `device`).
- `adb reboot` from recovery sets recovery again; zero misc first to boot Android.
- Open: system_server main thread blocked; audio AIDL HALs and camera provider still missing.

## Display pipeline fixed; next blocker is Codec2 (2026-11-26 late)
- Root cause of the frozen boot animation: vendor `hwcomposer.mt6877.so` calls `AbortMessager::abort()` from
  `HWCBuffer::setReleaseFenceFd` ("fdleak detect") when a layer's previous release fence is still stored. The bridge's
  crash handler parked the binder thread, so SurfaceFlinger/system_server blocked and the Watchdog killed system_server.
- Fix: patch 4 bytes in the vendor lib at file offset 0xb9da4 (`cbz w9,..` -> `b 0xb9e18`, bytes `1d 00 00 14`) so the
  non-aborting path (warn + close old fd) is always taken. Applied through `mk-pc5.sh` (ovr/hwcomposer.mt6877.so).
- Bridge now logs present/release fences, per-step markers and has a watchdog thread that backtraces a stuck executeCommands.
- With the patch the HWC no longer aborts, frames flow, SystemUI/launcher start, sys.boot_completed=1 is reached.
- New blocker: system_server and SystemUI segfault in `libcodec2_vndk.so` (`C2AllocatorIon::setUsageMapper`, null deref of
  this+0x38) when the first MediaCodec is created (vorbis decoder, client com.bsp.logmanager). The crash loop makes init
  reboot to recovery. Not yet root-caused (ion_open succeeded; no ion avc denials).

## SystemUI stable (2026-11-27)
- Codec2 crash root cause: Android 17 libion.so is a stub, kernel 4.14 needs legacy ION -> libion_shim.so bind-mounted over /system/lib64/libion.so (vendor rc `on init`).
- Vendor HWC abort (setReleaseFenceFd fdleak) fixed by 4-byte patch in hwcomposer.mt6877.so (0xb9da4: cbz -> b).
- SystemUI crash (`DisplayFeatureManager.setScreenEffect` NPE): "displayfeature" service only starts when `screen_effect_supported` > 0 in /product/etc/device_features/<ro.product.device>.xml; device is pissarropro but only tornado.xml existed. Fix: minimal pissarropro.xml (+pissarro.xml) in /vendor/etc/dfeat, bind-mounted over /product/etc/device_features.
- Result: displayfeature published, SystemUI pid stable, boot_completed=1.
- Next: verify lock screen/setup wizard/touch visually, audio HAL, camera provider.

## Update 2026-11-27
- Device name kept as `tornado` (ro.product.odm.device in /odm build props); fixes MiuiCamera "APK version error". Full tornado device_features installed.
- SystemUI/libhwui blur: persist.sys.support_view_smoothcorner / support_window_smoothcorner = true (set from vendor rc on ro.persistent_properties.ready and boot_completed); blur works.
- Vibration: vendor.xiaomi.hardware.vibratorfeature.service registers IVibrator/vibratorfeature only; a byte-patched copy (".default", "/vibratorfeature" -> "/default") is started as vendor.vibrator-default and declared as IVibrator/default. The MTK stub vibrator HAL is disabled and its vintf fragment emptied; the Xiaomi fragment lost override="true". Touch haptics also needed `settings put system haptic_feedback_enabled 1`.
- Known open: occasional jank in blur transitions (GPU client composition, synthetic vsync), white flash / long black on screen on/off, Mi account card position in Settings, BT MAC placeholder, untested: SIM/calls, fingerprint/face, sensors, GPS, NFC, fast charge.

## Update 2026-11-27 (late): SELinux perf, CPU floor, sound, OTA
- SELinux: perf lookup rules for `platform_app_36`/`priv_app_36`/`system_app`/`audioserver` -> `hal_power_hwservice`, vibrator service_manager rule, `(typepermissive vendor_init)`; policy built with Android secilc in QEMU (`work/build-secilc-qemu30c.sh`, 900s timeout). Editing vendor_sepolicy.cil on the vendor image has no effect (precompiled policy).
- CPU: min freq floor set on boot_completed (policy0 900000, policy6 740000). SystemUI jank 1.19%.
- Settings defaults (haptic_feedback_enabled, sound_effects_enabled, ringtone, alarm, ringer mode) are null after flash and must be set manually.
- Keyboard click / system sound effects still broken: system_server's in-process Codec2 fails with NO_MEMORY (`/dev/ion` only, no `/dev/dma_heap`). WAV replacement tried and does not help (also /product/media is an mi_ext overlay mounted after `on init`). Fix needs dma_heap in the kernel or a libdmabufheap->ION shim. Ringtones work (media.swcodec path).
- libhwui SmoothCorner crash (once per boot in SystemUI): bind-mount of a patched libhwui rejected (label/hang); accepted as known issue. Leftover libhwui/sfx blocks removed from zz_netd_override.rc.
- OTA 4.0.8.0 is for the donor device (tornado = Redmi 15C 5G): never install. Updater cannot be disabled via pm; turn off auto-download in Updater settings. 4.0.8.0 full ROM images extracted (donor-4080), but port system diverges from donor in ~1580 files so a diff-based re-port is not feasible; staying on 4.0.6.0.
- Google "uncertified device": register the GSF ID (not Android ID) at google.com/android/uncertified; verified boot state is orange (strong integrity will not pass).
- OPEN: control panel/notification shade screen recording from user (gray background, lag, once-per-boot SystemUI crash) - revisit; Settings layout like newer HyperOS (needs other ROM's Settings); screen-on white flash; (fast charge: confirmed working 2026-11-27); Uniperf service absent; BT MAC placeholder.

## GSF ID / Play Protect (2026-11-27)
- محاولات قراءة gservices.db عند الإقلاع عبر vendor rc (exec، service، copy داخل on property:sys.boot_completed) لم تُنفَّذ؛ لم تظهر حتى خواص الفحص. السبب غير معروف.
- adb root مرفوض (user build). رسالة 'الجهاز غير معتمد' تبقى؛ الـ bootloader مفتوح ولا يُقفل أبدًا.
- أُزيلت كل كتل gsf من zz_netd_override.rc وأُعيد الفلاش (Slot A) ونُظّف الهاتف.

## وميض الشاشة عند التشغيل (2026-11-27)
- السبب: SystemUI (system_app) كان يُرفض قراءة keyguard_config_prop و last_boot_reason_prop عند كل تشغيل للشاشة (8 رفضات).
- الإصلاح: قاعدتا allow في pissarro-extra.cil ثم إعادة بناء السياسة في QEMU وفلاش vendor (Slot A). بعدها: صفر رفض، واختفى الوميض الأبيض (تأكيد المستخدم).
- المتبقي من الرفض (غير مؤثر): qemu_hw_prop وقراءة مجلد system.

## libhwui SmoothCorner crash FIXED (2026-11-27)
- الانهيار: SystemUI RenderThread, SmoothCorner::drawSmoothCorner مع x0 فارغ (libhwui 4.0.6.0, الدالة عند 0x7eb2e0).
- الترقيع: استبدال bti c عند 0x7eb2e0 بـ cbz x0 -> ret (0x7eb13c)، البايتات e0f2ffb4. ملاحظة: المعالج لا يفرض BTI.
- الصورة system_a صارت erofs معاد بناؤها (fakeroot + mkfs.erofs -zlz4hc,12 بدون -C65536؛ big_pcluster يحتاج kernel 5.13 وكسر الإقلاع) + hashtree جديد + vbmeta_system معاد توقيعه بـ resign-key.pem.
- صورة النظام الحالية = donor 4.0.6.0 + ترقيع libhwui + تعليق reboot_on_failure لـ netd1shot في netd.rc (لازم، وإلا إعادة تشغيل netd1shot-fail).
- الأدوات في tools/hwui-patch (السكربتات تفترض مسارات pissarro-port-lab على MONSTER).
- اختبار: أول فتح للوحة التحكم بعد الإقلاع بلا انهيار، الـ blur يعمل.

## libhwui media-card fix (root cause)
SmoothCorner is created per-thread by a lambda (0xa63b50) registered only on RenderThread. Draw threads without it crashed (null this) and the old guard skipped drawing (transparent media card). New patch: stub in zero padding at 0xda8300 creates the thread-local SmoothCorner on demand, then continues drawSmoothCorner. Verified on device: no first-open crash, media card background draws. See tools/hwui-patch/patch.py.

## Keyboard click sound (still broken) - attempts 2026-11-27
Log: CCodecBufferChannel "start: cannot allocate memory at all" -> NO_MEMORY while preparing INPUT buffers of in-process c2.android.vorbis.decoder in system_server (SoundPool load fails). Note "required system resources: 6" is only a warning (6=BAD_STATE).
Tried (none fixed it): (1) libion_shim with synthetic heap query; (2) removing c2.android.vorbis from vendor media_codecs_c2.xml; (3) patching A17 libdmabufheap (ION removed: OpenDmabufHeap->open /dev/ion, DmabufAlloc->legacy ION alloc/share; see tools/sound-fix-attempts). Direct ION alloc from shell works (heap mask 1 or 4 or 0x400, flags 0/1), no SELinux denials. Unknown which allocator/call actually fails; needs root/strace or deeper RE of libcodec2_vndk allocator selection (allocatorID 16).

## "Device not certified" / GSF ID (2026-11-27)
Built a tiny APK (READ_GSERVICES) and used Device ID (tw.reh.deviceid): both get android_id = null / "Unknown" from content://com.google.android.gsf.gservices although permission is granted. GMS CheckinTask sends requests and receives responses, so the ID cannot be read without root. Registration at google.com/android/uncertified not possible; left as is (bootloader stays unlocked).
