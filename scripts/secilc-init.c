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
static void wr(int fd, const char *s, long n) { sc(64, fd, (u64)s, n, 0, 0); }
static void puts_(const char *s) { long n = 0; while (s[n]) n++; wr(1, s, n); }
static void putnum(long v)
{
  char b[24]; int i = 23; b[i] = 0; int neg = v < 0; u64 u = neg ? -v : v;
  if (!u) b[--i] = '0';
  while (u) { b[--i] = '0' + (u % 10); u /= 10; }
  if (neg) b[--i] = '-';
  puts_(b + i); puts_("\n");
}
static char buf[8 * 1024 * 1024];
static const char B64[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

void _start(void)
{
  const char *args[] = {"/system/bin/secilc", "-m", "-M", "true", "-G", "-N", "-c", "33", "-o", "/policy.out", "-f", "/contexts.out",
    "/cil/plat_sepolicy.cil", "/cil/plat-mapping.cil", "/cil/plat-compat.cil", "/cil/ext-system_ext_sepolicy.cil",
    "/cil/ext-31.0.cil", "/cil/plat-pub-mdnsd-probe.cil", "/cil/vendor-process-probe.cil", "/cil/pissarro-extra.cil", 0};
  const char *env[] = {"LD_LIBRARY_PATH=/system/lib64/bootstrap", 0};
  sc(40, (u64)"proc", (u64)"/proc", (u64)"proc", 0, 0);
  long pid = sc(220, 17, 0, 0, 0, 0);
  if (pid == 0) {
    sc(221, (u64)"/system/bin/secilc", (u64)args, (u64)env, 0, 0);
    puts_("secilc exec failed\n");
    sc(93, 1, 0, 0, 0, 0);
  }
  int st = 0;
  sc(260, pid, (u64)&st, 0, 0, 0);
  puts_("SECILC-STATUS "); putnum(st);

  long fd = sc(56, (u64)-100, (u64)"/policy.out", 0, 0, 0);
  puts_("POLICY-OPEN "); putnum(fd);
  long n = 0;
  if (fd >= 0) {
    for (;;) {
      long r = sc(63, fd, (u64)(buf + n), sizeof(buf) - n, 0, 0);
      if (r <= 0) break;
      n += r;
    }
  }
  puts_("POLICY-SIZE "); putnum(n);

  long m = sc(40, (u64)"selinuxfs", (u64)"/selinux", (u64)"selinuxfs", 0, 0);
  puts_("MOUNT-SELINUXFS "); putnum(m);
  long lf = sc(56, (u64)-100, (u64)"/selinux/load", 1, 0, 0);
  puts_("LOAD-OPEN "); putnum(lf);
  if (lf >= 0 && n > 0) {
    long w = sc(64, lf, (u64)buf, n, 0, 0);
    puts_("LOAD-RESULT "); putnum(w);
  }

  puts_("BEGIN-POLICY-B64\n");
  long i = 0; int col = 0;
  while (i < n) {
    u64 v = (unsigned char)buf[i] << 16;
    int k = 1;
    if (i + 1 < n) { v |= (unsigned char)buf[i + 1] << 8; k = 2; }
    if (i + 2 < n) { v |= (unsigned char)buf[i + 2]; k = 3; }
    char o[4];
    o[0] = B64[(v >> 18) & 63]; o[1] = B64[(v >> 12) & 63];
    o[2] = k > 1 ? B64[(v >> 6) & 63] : '='; o[3] = k > 2 ? B64[v & 63] : '=';
    wr(1, o, 4);
    i += 3; col += 4;
    if (col >= 76) { wr(1, "\n", 1); col = 0; }
  }
  puts_("\nEND-POLICY-B64\n");
  sc(142, 0xfee1dead, 672274793, 0x4321fedc, 0, 0);
  for (;;) { }
}
