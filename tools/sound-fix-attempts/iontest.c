typedef unsigned long u64; typedef long i64;
static i64 sc(i64 n, i64 a, i64 b, i64 c, i64 d){ register i64 x8 __asm__("x8")=n; register i64 x0 __asm__("x0")=a; register i64 x1 __asm__("x1")=b; register i64 x2 __asm__("x2")=c; register i64 x3 __asm__("x3")=d; __asm__ volatile("svc #0":"+r"(x0):"r"(x8),"r"(x1),"r"(x2),"r"(x3):"memory"); return x0; }
static void pr(const char*s, i64 v){ char b[96]; int n=0; while(*s) b[n++]=*s++; b[n++]='='; if(v<0){b[n++]='-'; v=-v;} char t[24]; int k=0; if(!v) t[k++]='0'; while(v){t[k++]='0'+v%10; v/=10;} while(k) b[n++]=t[--k]; b[n++]='\n'; sc(64,1,(i64)b,n,0); }
struct la { u64 len, align; unsigned mask, flags; int handle; int pad; };
void _start(void){
  int fd = sc(56,-100,(i64)"/dev/ion",0x80000,0); pr("open",fd);
  unsigned masks[] = {1,2,4,8,0x10,0x20,0x400,0xffffffff};
  unsigned flg[] = {0,1};
  for(int m=0;m<8;m++) for(int f=0;f<2;f++){
    struct la a={4096,0,masks[m],flg[f],0,0};
    i64 r = sc(29,fd,0xc0204900,(i64)&a,0);
    pr("mask",masks[m]); pr(" flags",flg[f]); pr("  alloc",r);
    if(r==0){ int hh[2]={a.handle,0}; i64 s=sc(29,fd,0xc0084904,(i64)hh,0); pr("  share",s); pr("  fd",hh[1]); int fr=a.handle; sc(29,fd,0xc0044901,(i64)&fr,0); if(s==0) sc(57,hh[1],0,0,0);} }
  sc(93,0,0,0,0);
}
