// Minimal libion replacement for kernels with ION (4.14). Android 17 libion is a stub returning -1.
typedef unsigned long size_t; typedef long off_t; typedef unsigned long uintptr_t;
typedef unsigned int uint32_t; typedef unsigned long uint64_t;
#define NULL ((void*)0)
extern int open(const char*, int, ...); extern int close(int); extern int ioctl(int, int, ...);
extern int* __errno(void); extern void* mmap(void*, size_t, int, int, int, off_t);
#define errno (*__errno())
#define O_RDONLY 0
#define O_CLOEXEC 02000000
#define MAP_FAILED ((void*)-1)
static void* memset(void* p, int c, size_t n){ unsigned char* d=p; while(n--) *d++=(unsigned char)c; return p; }
#define _IOC(d,t,n,sz) (((d)<<30)|((sz)<<16)|((t)<<8)|(n))
#define _IOWR(t,n,T) _IOC(3u,t,n,sizeof(T))
typedef int ion_user_handle_t;
struct legacy_alloc { size_t len; size_t align; unsigned int heap_id_mask; unsigned int flags; ion_user_handle_t handle; };
struct legacy_handle { ion_user_handle_t handle; };
struct legacy_fd { ion_user_handle_t handle; int fd; };
struct modern_alloc { uint64_t len; uint32_t heap_id_mask; uint32_t flags; uint32_t fd; uint32_t unused; };
struct heap_query { uint32_t cnt; uint32_t reserved0; uint64_t heaps; uint32_t reserved1; uint32_t reserved2; };
struct ion_sync { int fd; };

#define IOC_ALLOC_LEGACY _IOWR('I', 0, struct legacy_alloc)
#define IOC_FREE_LEGACY _IOWR('I', 1, struct legacy_handle)
#define IOC_SHARE_LEGACY _IOWR('I', 4, struct legacy_fd)
#define IOC_IMPORT_LEGACY _IOWR('I', 5, struct legacy_fd)
#define IOC_SYNC_LEGACY _IOWR('I', 7, struct ion_sync)
#define IOC_ALLOC_MODERN _IOWR('I', 0, struct modern_alloc)
#define IOC_HEAP_QUERY _IOWR('I', 8, struct heap_query)

int ion_open(void) { return open("/dev/ion", O_RDONLY | O_CLOEXEC); }
int ion_close(int fd) { return close(fd); }
int ion_is_legacy(int fd) {
    struct heap_query q; memset(&q, 0, sizeof q);
    int r = ioctl(fd, IOC_HEAP_QUERY, &q);
    return r < 0 ? 1 : 0;
}
int ion_is_using_modular_heaps(int fd) { (void)fd; return 0; }
int ion_alloc(int fd, size_t len, size_t align, unsigned int heap_mask, unsigned int flags, ion_user_handle_t* handle) {
    struct legacy_alloc a; memset(&a, 0, sizeof a);
    a.len = len; a.align = align; a.heap_id_mask = heap_mask; a.flags = flags;
    int r = ioctl(fd, IOC_ALLOC_LEGACY, &a);
    if (r < 0) return -errno;
    *handle = a.handle; return 0;
}
int ion_free(int fd, ion_user_handle_t handle) {
    struct legacy_handle h = {handle};
    return ioctl(fd, IOC_FREE_LEGACY, &h);
}
int ion_share(int fd, ion_user_handle_t handle, int* share_fd) {
    struct legacy_fd s = {handle, -1};
    int r = ioctl(fd, IOC_SHARE_LEGACY, &s);
    if (r < 0) return -errno;
    *share_fd = s.fd; return 0;
}
int ion_import(int fd, int share_fd, ion_user_handle_t* handle) {
    struct legacy_fd s = {0, share_fd};
    int r = ioctl(fd, IOC_IMPORT_LEGACY, &s);
    if (r < 0) return -errno;
    *handle = s.handle; return 0;
}
int ion_map(int fd, ion_user_handle_t handle, size_t length, int prot, int flags, off_t offset, unsigned char** ptr, int* map_fd) {
    int sfd = -1;
    int r = ion_share(fd, handle, &sfd);
    if (r < 0) return r;
    void* p = mmap(NULL, length, prot, flags, sfd, offset);
    if (p == MAP_FAILED) { int e = -errno; close(sfd); return e; }
    *ptr = p; *map_fd = sfd; return 0;
}
int ion_alloc_fd(int fd, size_t len, size_t align, unsigned int heap_mask, unsigned int flags, int* handle_fd) {
    if (ion_is_legacy(fd)) {
        ion_user_handle_t h = 0;
        int r = ion_alloc(fd, len, align, heap_mask, flags, &h);
        if (r < 0) return r;
        r = ion_share(fd, h, handle_fd);
        ion_free(fd, h);
        return r;
    }
    struct modern_alloc a; memset(&a, 0, sizeof a);
    a.len = len; a.heap_id_mask = heap_mask; a.flags = flags;
    int r = ioctl(fd, IOC_ALLOC_MODERN, &a);
    if (r < 0) return -errno;
    *handle_fd = (int)a.fd; return 0;
}
int ion_sync_fd(int fd, int handle_fd) {
    struct ion_sync s = {handle_fd};
    return ioctl(fd, IOC_SYNC_LEGACY, &s);
}
struct ion_heap_data { char name[32]; uint32_t type; uint32_t heap_id; uint32_t reserved0, reserved1, reserved2; };
int ion_query_heap_cnt(int fd, int* cnt) {
    struct heap_query q; memset(&q, 0, sizeof q);
    int r = ioctl(fd, IOC_HEAP_QUERY, &q);
    if (r < 0) { *cnt = 1; return 0; }  /* legacy ION: synthesize one system heap */
    *cnt = (int)q.cnt; return 0;
}
int ion_query_get_heaps(int fd, int cnt, void* buffers) {
    struct heap_query q; memset(&q, 0, sizeof q);
    q.cnt = cnt; q.heaps = (uint64_t)(uintptr_t)buffers;
    int r = ioctl(fd, IOC_HEAP_QUERY, &q);
    if (r < 0) {
        struct ion_heap_data* h = (struct ion_heap_data*)buffers;
        if (cnt < 1) return 0;
        memset(h, 0, sizeof *h);
        const char* n = "ion_system_heap"; for (int i = 0; n[i]; i++) h->name[i] = n[i];
        h->type = 0; h->heap_id = 0;
        return 0;
    }
    return 0;
}
