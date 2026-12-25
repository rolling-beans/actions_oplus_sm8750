/* Host-only boundary tests. No kernel module, device nodes or actual timers. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <limits.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>
typedef unsigned long long u64;
typedef int64_t s64, ktime_t;
#define MSEC_PER_SEC 1000
#define NSEC_PER_MSEC 1000000LL
#define NSEC_PER_SEC 1000000000LL
#define HZ 250
#define WARN_ON(x) assert(!(x))
#define time_after(a,b) ((long)((b)-(a))<0)
#define time_after_eq(a,b) ((long)((a)-(b))>=0)
#define do_div(v,b) ((v) /= (b))
#define spin_lock_irqsave(l,f) ((f)=0)
#define spin_unlock_irqrestore(l,f) ((void)(f))
#define mutex_lock(l) ((void)0)
#define mutex_unlock(l) ((void)0)
#define capable(c) true
#define IS_ERR(p) (!(p))
#define PTR_ERR(p) (-EINVAL)
#define wakelocks_lru_most_recent(p) ((void)0)
#define wakelocks_gc() ((void)0)
#define ktime_to_ns(x) (x)
static const char *skip_spaces(const char *p) { while (isspace(*p)) ++p; return p; }
static int kstrtou64(const char *s, int radix, u64 *out) {
    char *end;
    *out = strtoull(s, &end, radix);
    return end == s || (*end && strcmp(end,"\n"));
}
struct timer_list { unsigned long bucket; };
struct wakeup_source { struct timer_list timer; unsigned long timer_expires; int expire_count; bool active; };
struct device { struct { struct wakeup_source *wakeup; } power; };
struct wakelock { struct wakeup_source *ws; };
static struct wakeup_source state;
static struct wakelock single = {&state};
static struct device dev0 = {{&state}};
static unsigned long jiffies;
static unsigned int requested;
static int hook;
#define from_timer(ws,t,member) ((struct wakeup_source *)((char *)(t)-offsetof(struct wakeup_source,member)))
static struct wakelock *wakelock_lookup_add(const char *p, size_t n, bool add) {
    (void)add;
    return n==10 && !memcmp(p,"zygote_kwl",10) ? &single : NULL;
}
static void del_timer(struct timer_list *t) { t->bucket=0; }
static void wakeup_source_report_event(struct wakeup_source *ws, bool hard) {
    assert(!hard); ws->active=true;
}
static void wakeup_source_deactivate(struct wakeup_source *ws) {
    ws->active=false; ws->timer_expires=0; del_timer(&ws->timer);
}
/* Optional observed instruction sequence in the #37 Qualcomm callback. */
static void trace_android_vh_timer_calc_index(unsigned int lvl, unsigned long *exp) {
    (void)lvl;
    if (hook) --*exp;
}
#include "extract.h"
static void mod_timer(struct timer_list *t, unsigned long exp) {
    calc_wheel_index(exp, jiffies, &t->bucket);
}
static unsigned long msecs_to_jiffies(unsigned int m) {
    requested=m;
    return __msecs_to_jiffies(m);
}
#include "events.h"
static void reset(unsigned long now) {
    state=(struct wakeup_source){0};
    jiffies=now; requested=0;
}
static void log_case(const char *label) {
    printf("%s %d %u %lu %lu %d %d\n", label, hook, requested, state.timer_expires,
           state.timer.bucket, state.active, state.expire_count);
}
static void fire_at(unsigned long when) {
    jiffies=when;
    if (state.timer.bucket && when>=state.timer.bucket) {
        state.timer.bucket=0; /* timer detached before callback */
        pm_wakeup_timer_fn(&state.timer);
    }
}
int main(void) {
    assert(sizeof(long)==8 && sizeof(unsigned)==4);
    for (hook=0; hook<2; ++hook) {
        for (unsigned phase=0;phase<8;++phase) {
            reset(phase);
            assert(!pm_wake_lock("zygote_kwl"));
            printf("phase%u ",phase); log_case("start");
            fire_at(phase+124); assert(state.active);
            fire_at(phase+134); log_case("after134");
        }
        reset(0); assert(!pm_wake_lock("zygote_kwl 0")); log_case("zero");
        reset(0); assert(!pm_wake_lock("zygote_kwl\n")); log_case("newline");
        reset(0); assert(!pm_wake_lock("zygote_kwl 1000001")); log_case("round");
        reset(0); assert(!pm_wake_lock("zygote_kwl 2000000000")); log_case("long");
        jiffies=75; assert(!pm_wake_lock("zygote_kwl")); log_case("long_plain");
        reset(0); assert(!pm_wake_lock("zygote_kwl"));
        jiffies=75; assert(!pm_wake_lock("zygote_kwl")); log_case("repeat");
        assert(!pm_wake_unlock("zygote_kwl")); log_case("unlock");
        for (int i=0;i<8;i++) {
            const s64 ns[]={-2000000,-1999999,-999999,0,1,100000000,1999999999,2000000000};
            reset(0);
            int ret=alarm_window(&dev0, ns[i]);
            printf("ns%lld_ret%d ", (long long)ns[i], ret);
            log_case("alarm");
            if (i==0) { fire_at(state.timer.bucket); log_case("late_alarm_at_bucket"); }
        }
    }
}
