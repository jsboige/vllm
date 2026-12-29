/* libnvidia-ml.so.1 of replacement: hides the cards that NVML counts but can no longer open.
 *
 * A card that fell off the PCIe bus stays in nvmlDeviceGetCount, and asking for its handle fails.
 * NCCL walks every index at start and gives up at the first failure, so two healthy cards cannot
 * talk to each other (measured 2026-12-29 00:25Z: "nvmlDeviceGetHandleByIndex(1) failed").
 * This library renumbers the healthy cards 0..n-1. Every other symbol comes from the real library,
 * its DT_NEEDED dependency: dlsym() on a handle also searches the dependencies.
 *
 * Build: build_nvml_shim.sh (the dependency has to be recorded as a path, see there).
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <pthread.h>
#include <stddef.h>

typedef void *dev_t_;
typedef int (*count_fn)(unsigned int *);
typedef int (*index_fn)(unsigned int, dev_t_ *);
typedef int (*getidx_fn)(dev_t_, unsigned int *);

#define REAL "/usr/lib/wsl/lib/libnvidia-ml.so.1"
#define MAXDEV 64

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static unsigned int real_index[MAXDEV];
static int healthy = -1;
static count_fn r_count;
static index_fn r_handle;
static getidx_fn r_getidx;

/* 0 when the map is ready, else the NVML error of the real library. */
static int build_map(void) {
    int rc = 0;
    pthread_mutex_lock(&lock);
    if (healthy < 0) {
        void *h = dlopen(REAL, RTLD_NOW | RTLD_LOCAL);
        unsigned int n = 0;
        if (h) {
            r_count = (count_fn)dlsym(h, "nvmlDeviceGetCount_v2");
            r_handle = (index_fn)dlsym(h, "nvmlDeviceGetHandleByIndex_v2");
            r_getidx = (getidx_fn)dlsym(h, "nvmlDeviceGetIndex");
        }
        if (!h || !r_count || !r_handle) {
            rc = 12; /* NVML_ERROR_LIBRARY_NOT_FOUND */
        } else if ((rc = r_count(&n)) == 0) {
            int k = 0;
            dev_t_ d;
            for (unsigned int i = 0; i < n && i < MAXDEV; i++)
                if (r_handle(i, &d) == 0) real_index[k++] = i;
            healthy = k;
        }
    }
    pthread_mutex_unlock(&lock);
    return rc;
}

int nvmlDeviceGetCount_v2(unsigned int *count) {
    int rc = build_map();
    if (rc) return rc;
    if (!count) return 2; /* NVML_ERROR_INVALID_ARGUMENT */
    *count = (unsigned int)healthy;
    return 0;
}

int nvmlDeviceGetHandleByIndex_v2(unsigned int index, dev_t_ *device) {
    int rc = build_map();
    if (rc) return rc;
    if (index >= (unsigned int)healthy) return 2;
    return r_handle(real_index[index], device);
}

int nvmlDeviceGetIndex(dev_t_ device, unsigned int *index) {
    unsigned int real = 0;
    int rc = build_map();
    if (rc) return rc;
    if (!r_getidx) return 13; /* NVML_ERROR_FUNCTION_NOT_FOUND */
    if ((rc = r_getidx(device, &real))) return rc;
    for (int k = 0; k < healthy; k++)
        if (real_index[k] == real) { *index = (unsigned int)k; return 0; }
    return 6; /* NVML_ERROR_NOT_FOUND */
}

int nvmlDeviceGetCount(unsigned int *count) { return nvmlDeviceGetCount_v2(count); }
int nvmlDeviceGetHandleByIndex(unsigned int index, dev_t_ *device) {
    return nvmlDeviceGetHandleByIndex_v2(index, device);
}
