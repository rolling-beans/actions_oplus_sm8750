/* SPDX-License-Identifier: GPL-2.0-only
 * Sparse /dev/kmsg evidence, not a crash handler. No kernel writes, wake locks,
 * periodic wakeups, shell commands, network, or deletion of previous evidence.
 */
#define _GNU_SOURCE
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#define EVENT_MAX 16
#define EVENT_BYTES 16384
#define RING_LINES 32
#define RING_BYTES 256
#define READ_BYTES 65536
#define STATUS_BYTES 8192

enum kind { NONE, PANIC, WATCHDOG, REMOTEPROC, POWER, SHUTDOWN, REGULATOR, ERROR, KINDS };
static const char *const names[KINDS] = {
    "none", "panic_oops", "watchdog_rcu", "remoteproc", "power_fabric",
    "shutdown_message", "regulator_alarm", "kernel_error"
};
static const unsigned budgets[KINDS] = {0, 3, 3, 3, 3, 2, 1, 4};
static volatile sig_atomic_t stopping;

struct recorder {
    int dirfd, active;
    size_t active_bytes;
    unsigned active_tail, used, noncritical, counts[KINDS], ring_head, ring_count;
    uint64_t lost;
    char ring[RING_LINES][RING_BYTES];
};

static void stop_handler(int sig) { (void)sig; stopping = 1; }

static int write_all(int fd, const void *buf, size_t size)
{
    const char *p = buf;
    while (size) {
        ssize_t n = write(fd, p, size);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return -1;
        p += n;
        size -= (size_t)n;
    }
    return 0;
}

static int durable(int fd)
{
#ifdef POWERDIAG_TEST
    if (getenv("POWERDIAG_TEST_SYNC_FAIL")) { errno = EIO; return -1; }
#endif
    return fdatasync(fd);
}

static int status_file(int dirfd, const char *name, const char *message)
{
    int flags = O_WRONLY | O_APPEND | O_NOFOLLOW | O_CLOEXEC;
    int fd = openat(dirfd, name, flags | O_CREAT | O_EXCL, 0600);
    bool created = fd >= 0;
    if (fd < 0 && errno == EEXIST) fd = openat(dirfd, name, flags);
    struct stat st;
    if (fd < 0) return -1;
    if (flock(fd, LOCK_EX | LOCK_NB)) { close(fd); return 0; }
    int result = 0;
    if (fstat(fd, &st) == 0 && S_ISREG(st.st_mode) && st.st_uid == geteuid() &&
        st.st_nlink == 1 && (st.st_mode & 0077) == 0 && st.st_size < STATUS_BYTES) {
        struct timespec boot = {0}, wall = {0};
        char line[512];
        clock_gettime(CLOCK_BOOTTIME, &boot);
        clock_gettime(CLOCK_REALTIME, &wall);
        int n = snprintf(line, sizeof(line), "wall=%lld uptime=%lld.%09ld %s\n",
                         (long long)wall.tv_sec, (long long)boot.tv_sec, boot.tv_nsec, message);
        if (n > 0) {
            size_t len = (size_t)n < sizeof(line) ? (size_t)n : sizeof(line) - 1;
            size_t left = (size_t)(STATUS_BYTES - st.st_size);
            if (len > left) len = left;
            if (write_all(fd, line, len) || durable(fd)) {
                fprintf(stderr, "powerdiag: status persistence failed: %s\n", strerror(errno));
                result = -1;
            }
        }
    }
    close(fd);
    if (created && fsync(dirfd)) result = -1;
    return result;
}

static void status(struct recorder *r, const char *message)
{
    (void)status_file(r->dirfd, "recorder-status.txt", message);
}

static bool private_directory(int fd)
{
    struct stat st;
    return fstat(fd, &st) == 0 && S_ISDIR(st.st_mode) &&
           st.st_uid == geteuid() && (st.st_mode & 0777) == 0700;
}

static bool valid_boot_id(const char *id)
{
    if (strlen(id) != 36) return false;
    for (size_t i = 0; i < 36; i++) {
        if (i == 8 || i == 13 || i == 18 || i == 23) {
            if (id[i] != '-') return false;
        } else if (!((id[i] >= '0' && id[i] <= '9') || (id[i] >= 'a' && id[i] <= 'f'))) return false;
    }
    return true;
}

static int boot_directory(const char *path)
{
    const char *id = strrchr(path, '/');
    if (!id || !valid_boot_id(id + 1)) { errno = EINVAL; return -1; }
#ifndef POWERDIAG_TEST
    static const char prefix[] = "/data/adb/powerdiag/boots/";
    if (strncmp(path, prefix, sizeof(prefix) - 1) != 0 || path + sizeof(prefix) - 1 != id + 1) {
        errno = EINVAL;
        return -1;
    }
#endif
    int fd = open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return -1;
    if (!private_directory(fd)) { close(fd); errno = EPERM; return -1; }
    int marker = openat(fd, ".powerdiag-format", O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    char buf[32] = {0};
    ssize_t n = marker < 0 ? -1 : read(marker, buf, sizeof(buf) - 1);
    if (marker >= 0) close(marker);
    if (n != 13 || strcmp(buf, "powerdiag-v1\n") != 0) {
        close(fd); errno = EINVAL; return -1;
    }
    return fd;
}

/* A boot directory can be new even when its own fsync succeeds. Commit its
 * containing directories too: boots, powerdiag, and /data/adb. Host fixtures
 * use the same three-level layout inside their temporary directory. */
static int sync_parents(int bootfd)
{
    int fd = dup(bootfd);
    if (fd < 0) return -1;
    int result = 0;
    for (unsigned level = 0; level < 3; level++) {
        int parent = openat(fd, "..", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
        close(fd);
        if (parent < 0) return -1;
        fd = parent;
        if (fsync(fd)) result = -1;
    }
    close(fd);
    return result;
}

/* Sync only this module's bounded snapshot files. Never sync the whole FS,
 * follow links, recurse into unknown subdirectories, or change any content. */
static int seal_directory(int dirfd, bool pstore_allowed)
{
    int dupfd = dup(dirfd);
    if (dupfd < 0) return -1;
    DIR *dir = fdopendir(dupfd);
    if (!dir) { close(dupfd); return -1; }
    unsigned count = 0;
    int result = 0;
    struct dirent *entry;
    while ((entry = readdir(dir))) {
        if (entry->d_name[0] == '.' && strcmp(entry->d_name, ".powerdiag-format")) continue;
        if (++count > 64) { result = -1; break; }
        struct stat st;
        if (fstatat(dirfd, entry->d_name, &st, AT_SYMLINK_NOFOLLOW)) { result = -1; continue; }
        if (S_ISDIR(st.st_mode)) {
            if (pstore_allowed && strcmp(entry->d_name, "pstore") == 0) {
                int child = openat(dirfd, entry->d_name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
                if (child < 0) { result = -1; continue; }
                if (!private_directory(child) || seal_directory(child, false)) result = -1;
                close(child);
            }
            continue;
        }
        if (!S_ISREG(st.st_mode) || st.st_uid != geteuid() || st.st_nlink != 1 ||
            st.st_size > 2097152 || (st.st_mode & 0077) != 0) { result = -1; continue; }
        int file = openat(dirfd, entry->d_name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
        if (file < 0) { result = -1; continue; }
        if (durable(file)) result = -1;
        close(file);
    }
    closedir(dir);
    if (fsync(dirfd)) result = -1;
    return result;
}

static int events_directory(int bootfd)
{
    if (mkdirat(bootfd, "events", 0700) && errno != EEXIST) return -1;
    int fd = openat(bootfd, "events", O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
    if (fd < 0) return -1;
    if (!private_directory(fd)) { close(fd); errno = EPERM; return -1; }
    if (fsync(bootfd)) { close(fd); return -1; }
    return fd;
}

static bool word(const char *text, const char *needle)
{
    size_t len = strlen(needle);
    for (const char *p = text; (p = strstr(p, needle)) != NULL; p++) {
        bool before = p == text || !isalnum((unsigned char)p[-1]);
        bool after = !isalnum((unsigned char)needle[len - 1]) || !isalnum((unsigned char)p[len]);
        if (before && after) return true;
    }
    return false;
}

static enum kind classify(const char *message, unsigned priority)
{
    char lower[8192];
    size_t n = strlen(message);
    if (n >= sizeof(lower)) n = sizeof(lower) - 1;
    for (size_t i = 0; i < n; i++) lower[i] = (char)tolower((unsigned char)message[i]);
    lower[n] = '\0';
#define HAS(s) (strstr(lower, (s)) != NULL)
    if (HAS("kernel panic") || word(lower, "oops:") || HAS("internal error:") ||
        HAS("unable to handle kernel") || word(lower, "bug:") || HAS("fatal exception")) return PANIC;
    if (HAS("soft lockup") || HAS("hard lockup") || HAS("rcu stall") ||
        HAS("rcu_preempt detected stalls") || (HAS("watchdog") &&
        (HAS("bite") || HAS("bark") || HAS("timeout") || HAS("lockup")))) return WATCHDOG;
    if ((HAS("remoteproc") || HAS("subsys") || HAS("adsp") || HAS("cdsp") || HAS("modem")) &&
        (HAS("crash") || HAS("fatal") || HAS("watchdog") || HAS("failure"))) return REMOTEPROC;
    if (HAS("reboot: restarting") || HAS("reboot: power down") || HAS("reboot: system halted")) return SHUTDOWN;
    if (HAS("regulator alarm during runtime")) return REGULATOR;
    if ((word(lower, "rpmh") || word(lower, "aop") || word(lower, "llcc") ||
         word(lower, "ddr") || word(lower, "pmic") || word(lower, "spmi")) &&
        (HAS("timeout") || HAS("fault") || HAS("fatal") || HAS("failed") || HAS("error"))) return POWER;
    if ((priority & 7U) <= 3U) return ERROR;
    return NONE;
#undef HAS
}

static int active_write(struct recorder *r, const char *buf, size_t size)
{
    if (r->active < 0 || r->active_bytes >= EVENT_BYTES) return 0;
    if (size > EVENT_BYTES - r->active_bytes) size = EVENT_BYTES - r->active_bytes;
    if (write_all(r->active, buf, size)) return -1;
    r->active_bytes += size;
    return 0;
}

static void close_event(struct recorder *r)
{
    if (r->active < 0) return;
    if (durable(r->active)) status(r, "event_tail_fdatasync_failed; tail durability unconfirmed");
    else status(r, "event_tail_fdatasync_ok (storage hardware retention still not guaranteed)");
    close(r->active);
    r->active = -1;
    if (r->used >= EVENT_MAX) status(r, "EVENT_CAP_REACHED; recorder stops; previous events retained");
}

static void remember(struct recorder *r, const char *record)
{
    size_t len = strlen(record);
    bool truncated = len >= RING_BYTES - 2;
    if (len > RING_BYTES - 2) len = RING_BYTES - 2;
    memcpy(r->ring[r->ring_head], record, len);
    if (truncated && len >= 3) memcpy(r->ring[r->ring_head] + len - 3, "...", 3);
    r->ring[r->ring_head][len++] = '\n';
    r->ring[r->ring_head][len] = '\0';
    r->ring_head = (r->ring_head + 1) % RING_LINES;
    if (r->ring_count < RING_LINES) r->ring_count++;
}

static int start_event(struct recorder *r, enum kind kind, const char *record)
{
    char filename[64];
    int fd = -1;
    while (r->used < EVENT_MAX) {
        snprintf(filename, sizeof(filename), "event-%02u.txt", r->used++);
        fd = openat(r->dirfd, filename, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
        if (fd >= 0) break;
        if (errno != EEXIST) { status(r, "event_create_failed"); return -1; }
    }
    if (fd < 0) { status(r, "EVENT_CAP_REACHED; previous events retained"); return 0; }
    r->active = fd;
    r->active_bytes = 0;
    r->active_tail = 16;
    r->counts[kind]++;
    if (kind != PANIC && kind != WATCHDOG) r->noncritical++;
    struct timespec boot = {0}, wall = {0};
    clock_gettime(CLOCK_BOOTTIME, &boot);
    clock_gettime(CLOCK_REALTIME, &wall);
    char header[1024];
    int len = snprintf(header, sizeof(header),
        "format=powerdiag-event-v1\ncategory=%s\ncapture_wall=%lld.%09ld\ncapture_boottime=%lld.%09ld\nkmsg_overruns=%" PRIu64 "\n"
        "Only selected messages are persisted. Classification is a trigger, not a diagnosis.\n"
        "Prior lines are truncated to 254 bytes; full trigger is capped at 4096 bytes.\n"
        "A shutdown message does not establish user intent; absence proves nothing.\n"
        "--- prior context (RAM ring, oldest first) ---\n",
        names[kind], (long long)wall.tv_sec, wall.tv_nsec, (long long)boot.tv_sec, boot.tv_nsec, r->lost);
    if (len < 0 || (size_t)len >= sizeof(header) || active_write(r, header, (size_t)len)) goto fail;
    unsigned start = (r->ring_head + RING_LINES - r->ring_count) % RING_LINES;
    for (unsigned i = 0; i < r->ring_count; i++) {
        const char *line = r->ring[(start + i) % RING_LINES];
        if (active_write(r, line, strlen(line))) goto fail;
    }
    static const char marker[] = "--- trigger ---\n";
    if (active_write(r, marker, sizeof(marker) - 1)) goto fail;
    size_t record_len = strlen(record);
    if (record_len > 4096) record_len = 4096;
    static const char following[] = "\n--- following context (best effort) ---\n";
    if (active_write(r, record, record_len) || active_write(r, following, sizeof(following) - 1)) goto fail;
    /* Commit the trigger immediately; stack-tail capture has a separate sync. */
    if (durable(r->active) || fsync(r->dirfd)) status(r, "event_trigger_fdatasync_or_directory_fsync_failed");
    else status(r, "event_trigger_fdatasync_ok");
    return 0;
fail:
    status(r, "event_write_failed; partial file retained");
    close_event(r);
    return -1;
}

static void process_record(struct recorder *r, const char *record)
{
    unsigned pri;
    uint64_t seq, usec;
    int consumed = 0;
    enum kind kind = NONE;
    if (sscanf(record, "%u,%" SCNu64 ",%" SCNu64 ",%*[^;];%n", &pri, &seq, &usec, &consumed) == 3 && consumed > 0) {
        (void)seq; (void)usec;
        kind = classify(record + consumed, pri);
    }
    bool critical = kind == PANIC || kind == WATCHDOG;
    /* A panic/watchdog arriving during a noisy event must get an immediate
     * durable trigger, rather than waiting for its predecessor's tail timeout.
     * Per-kind budgets and the global event budget bound these extra syncs. */
    if (r->active >= 0 && critical && r->counts[kind] < budgets[kind] && r->used < EVENT_MAX)
        close_event(r);
    if (r->active >= 0) {
        if (active_write(r, record, strlen(record)) || active_write(r, "\n", 1)) {
            status(r, "event_tail_write_failed"); close_event(r);
        } else if (--r->active_tail == 0 || r->active_bytes >= EVENT_BYTES) close_event(r);
        remember(r, record);
        return;
    }
    /* Reserve six of sixteen slots for panic and watchdog categories. */
    if (kind != NONE && r->counts[kind] < budgets[kind] && (critical || r->noncritical < 10))
        (void)start_event(r, kind, record);
    remember(r, record);
}

static int record_device(struct recorder *r)
{
    int fd = open("/dev/kmsg", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) { status(r, "kmsg_unavailable; no SELinux or permission changes attempted"); return 1; }
    if (lseek(fd, 0, SEEK_END) < 0) { status(r, "kmsg_seek_end_failed"); close(fd); return 1; }
    status(r, "listening_from_current_end; no backlog replay; no wake alarm");
    char *buf = malloc(READ_BYTES + 1);
    if (!buf) { close(fd); return 1; }
    int result = 0;
    while (!stopping && (r->used < EVENT_MAX || r->active >= 0)) {
        struct pollfd pfd = {.fd = fd, .events = POLLIN};
        /* A timeout exists only while collecting the tail of a selected event.
         * poll does not wake a suspended Android system. Idle wait is infinite. */
        int ready = poll(&pfd, 1, r->active >= 0 ? 1000 : -1);
        if (ready < 0) { if (errno == EINTR) continue; result = 1; break; }
        if (!ready) { close_event(r); continue; }
        ssize_t n = read(fd, buf, READ_BYTES);
        if (n < 0) {
            if (errno == EINTR || errno == EAGAIN) continue;
            if (errno == EPIPE) { r->lost++; continue; }
            status(r, errno == EINVAL ? "kmsg_record_exceeds_64KiB_or_invalid_read" : "kmsg_read_failed");
            result = 1; break;
        }
        if (!n) { status(r, "kmsg_eof"); break; }
        buf[n] = '\0';
        process_record(r, buf);
    }
    close_event(r);
    free(buf);
    close(fd);
    return result;
}

#ifdef POWERDIAG_TEST
static int record_fixture(struct recorder *r, const char *path)
{
    FILE *f = fopen(path, "r");
    if (!f) return 1;
    char *line = NULL;
    size_t cap = 0;
    ssize_t len;
    while ((len = getline(&line, &cap, f)) >= 0 && (r->used < EVENT_MAX || r->active >= 0)) {
        if (len > 0 && line[len - 1] == '\n') line[--len] = '\0';
        if (!strcmp(line, "@EPIPE")) { r->lost++; continue; }
        if (!strcmp(line, "@QUIET")) { close_event(r); continue; }
        process_record(r, line);
    }
    close_event(r);
    free(line);
    fclose(f);
    return 0;
}
#endif

int main(int argc, char **argv)
{
    umask(0077);
    bool seal = argc == 3 && !strcmp(argv[1], "--seal");
    const char *path = seal ? argv[2] : argc == 2 ? argv[1] : NULL;
#ifdef POWERDIAG_TEST
    bool fixture = argc == 4 && !strcmp(argv[1], "--fixture");
    if (fixture) path = argv[3];
#endif
    if (!path) { fprintf(stderr, "usage: powerdiag-recorder [--seal] /data/adb/powerdiag/boots/BOOT-ID\n"); return 2; }
    int bootfd = boot_directory(path);
    if (bootfd < 0) { fprintf(stderr, "powerdiag: unsafe/unavailable boot directory: %s\n", strerror(errno)); return 1; }
    if (seal) {
        int result = seal_directory(bootfd, true);
        if (sync_parents(bootfd)) result = -1;
        if (status_file(bootfd, "snapshot-sync.txt", result ?
                        "snapshot_seal_failed; durability unconfirmed" :
                        "snapshot_seal_fdatasync_and_parent_directories_ok")) result = -1;
        close(bootfd);
        return result ? 1 : 0;
    }
    struct recorder r = {.dirfd = events_directory(bootfd), .active = -1};
    int parents_result = sync_parents(bootfd);
    close(bootfd);
    if (r.dirfd < 0) return 1;
    int lock = openat(r.dirfd, "recorder.lock", O_WRONLY | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (lock < 0) { close(r.dirfd); return 1; }
    if (flock(lock, LOCK_EX | LOCK_NB)) { close(lock); close(r.dirfd); return 0; }
    struct sigaction action = {.sa_handler = stop_handler};
    sigemptyset(&action.sa_mask);
    sigaction(SIGTERM, &action, NULL);
    sigaction(SIGINT, &action, NULL);
    status(&r, "recorder_start max_events=16 max_event_bytes=16384");
    if (parents_result) status(&r, "parent_directory_fsync_failed; path durability unconfirmed");
    int result;
#ifdef POWERDIAG_TEST
    if (fixture) result = record_fixture(&r, argv[2]);
    else
#endif
        result = record_device(&r);
    status(&r, "recorder_stopped; previous evidence retained");
    close(lock);
    close(r.dirfd);
    return result;
}
