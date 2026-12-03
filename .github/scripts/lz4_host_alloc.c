#include <stdlib.h>
#include <stddef.h>
static unsigned allocations, frees, live, failures;
static size_t last_size;
static int deny;
void host_reset(int fail) {
    if (live) abort();
    allocations = frees = failures = 0;
    last_size = 0; deny = fail;
}
void *host_kzalloc(size_t n) {
    void *p;
    last_size=n;
    if (deny) { failures++; return NULL; }
    p=calloc(1,n);
    if(p) { allocations++; live++; }
    else failures++;
    return p;
}
void host_kfree(void *p) {
    if (p) { if (!live) abort(); frees++; live--; free(p); }
}
unsigned host_allocations(void) {return allocations;}
unsigned host_frees(void) {return frees;}
unsigned host_live(void) {return live;}
unsigned host_failures(void) {return failures;}
size_t host_last_size(void) {return last_size;}
