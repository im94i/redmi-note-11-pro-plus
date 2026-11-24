/* Test first-stage init: tmpfs /dev (like real Android), mount partitions, load /sepolicy, exec Android init. */
typedef unsigned long u64;
static long sc(long nr, u64 a, u64 b, u64 c, u64 d, u64 e)
{
  register u64 x0 __asm__("x0") = a;
  register u64 x1 __asm__("x1") = b;
  register u64 x2 __asm__("x2") = c;
  register u64 x3 __asm__("x3") = d;
  register u64 x4 __asm__("x4") = e;
  register long x8 __asm__("x8") = nr;
  __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x8) : "memory");
  return (long)x0;
}
#define AT_FDCWD (-100)
static void puts_(const char *s) { long n = 0; while (s[n]) n++; sc(64, 1, (u64)s, n, 0, 0); }
static void putnum(long v)
{
  char b[24]; int i = 23; b[i] = 0; int neg = v < 0; u64 u = neg ? -v : v;
  if (!u) b[--i] = '0';
  while (u) { b[--i] = '0' + (u % 10); u /= 10; }
  if (neg) b[--i] = '-';
  puts_(b + i); puts_("\n");
}
static void rep(const char *what, long r) { puts_("pissarro-init: "); puts_(what); puts_(" = "); putnum(r); }
static long mount_(const char *src, const char *dst, const char *fs, u64 flags, const char *data)
{ return sc(40, (u64)src, (u64)dst, (u64)fs, flags, (u64)data); }
static void mkdir_(const char *p) { sc(34, AT_FDCWD, (u64)p, 0755, 0, 0); }
static u64 mkdev(u64 ma, u64 mi) { return ((ma & 0xfff) << 8) | (mi & 0xff) | ((mi & ~0xffUL) << 12) | ((ma & ~0xfffUL) << 32); }
static void mknod_(const char *p, u64 mode, u64 ma, u64 mi) { sc(33, AT_FDCWD, (u64)p, mode, mkdev(ma, mi), 0); }
static void sleep_ms(long ms) { long ts[2] = {ms / 1000, (ms % 1000) * 1000000L}; sc(101, (u64)ts, 0, 0, 0, 0); }
static u64 rdev_of(const char *path)
{
  unsigned char st[144];
  for (int i = 0; i < 400; i++) {
    if (sc(79, AT_FDCWD, (u64)path, (u64)st, 0, 0) == 0) return *(u64 *)(st + 32);
    sleep_ms(50);
  }
  return 0;
}
static char buf[8 * 1024 * 1024];

void _start(void)
{
  puts_("pissarro-init: start\n");
  rep("mount proc", mount_("proc", "/proc", "proc", 0, 0));
  rep("mount sysfs", mount_("sysfs", "/sys", "sysfs", 0, 0));
  mkdir_("/devtmp");
  rep("mount devtmpfs", mount_("devtmpfs", "/devtmp", "devtmpfs", 0, 0));
  u64 r1 = rdev_of("/devtmp/nvme0n1"), r2 = rdev_of("/devtmp/nvme0n2"), r3 = rdev_of("/devtmp/nvme0n3");
  rep("rdev nvme0n1", (long)r1); rep("rdev nvme0n2", (long)r2); rep("rdev nvme0n3", (long)r3);
  rep("mount tmpfs /dev", mount_("tmpfs", "/dev", "tmpfs", 2, "mode=0755"));
  mknod_("/dev/null", 020666, 1, 3);
  mknod_("/dev/zero", 020666, 1, 5);
  mknod_("/dev/random", 020666, 1, 8);
  mknod_("/dev/urandom", 020666, 1, 9);
  mknod_("/dev/kmsg", 020600, 1, 11);
  mknod_("/dev/console", 020600, 5, 1);
  mknod_("/dev/tty", 020666, 5, 0);
  mknod_("/dev/ptmx", 020666, 5, 2);
  sc(33, AT_FDCWD, (u64)"/dev/nvme0n1", 060600, r1, 0);
  sc(33, AT_FDCWD, (u64)"/dev/nvme0n2", 060600, r2, 0);
  sc(33, AT_FDCWD, (u64)"/dev/nvme0n3", 060600, r3, 0);
  mkdir_("/dev/pts"); mkdir_("/dev/socket");
  rep("mount devpts", mount_("devpts", "/dev/pts", "devpts", 0, "mode=0620,ptmxmode=0666"));
  rep("mount donor", mount_("/dev/nvme0n1", "/donor", "erofs", 1, 0));
  rep("bind system", mount_("/donor/system", "/system", 0, 4096, 0));
  rep("mount vendor", mount_("/dev/nvme0n2", "/vendor", "ext4", 1, "noload"));
  rep("mount system_ext", mount_("/dev/nvme0n3", "/system_ext", "erofs", 1, 0));
  rep("mount selinuxfs", mount_("selinuxfs", "/sys/fs/selinux", "selinuxfs", 0, 0));
  long fd = sc(56, AT_FDCWD, (u64)"/sepolicy", 0, 0, 0);
  long n = 0;
  if (fd >= 0) for (;;) { long r = sc(63, fd, (u64)(buf + n), sizeof(buf) - n, 0, 0); if (r <= 0) break; n += r; }
  rep("sepolicy bytes", n);
  long lf = sc(56, AT_FDCWD, (u64)"/sys/fs/selinux/load", 1, 0, 0);
  rep("open load", lf);
  if (lf >= 0 && n > 0) rep("load result", sc(64, lf, (u64)buf, n, 0, 0));
  if (lf >= 0) sc(57, lf, 0, 0, 0, 0);
  if (fd >= 0) sc(57, fd, 0, 0, 0, 0);
  const char *args[] = {"/system/bin/init", "second_stage", 0};
  const char *env[] = {"PATH=/system/bin", 0};
  puts_("pissarro-init: exec Android init\n");
  long er = sc(221, (u64)"/system/bin/init", (u64)args, (u64)env, 0, 0);
  rep("execve errno", er);
  unsigned char st[144]; long q = sc(79, AT_FDCWD, (u64)"/system/bin/init", (u64)st, 0, 0); rep("stat init", q);
  q = sc(79, AT_FDCWD, (u64)"/system/bin/bootstrap/linker64", (u64)st, 0, 0); rep("stat linker64", q);
  q = sc(79, AT_FDCWD, (u64)"/system/bin", (u64)st, 0, 0); rep("stat /system/bin", q);
  puts_("pissarro-init: exec failed\n");
  for (;;) sleep_ms(1000);
}
