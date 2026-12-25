/* Offline query for the verified #37 ODM policy using Android libsepol. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sepol/policydb/services.h>

static void check(int ok, const char *why) {
    if (!ok) {
        fprintf(stderr, "failed: %s\n", why);
        exit(1);
    }
}
static sepol_security_id_t sid(const char *n) {
    sepol_security_id_t s=0;
    check(!sepol_context_to_sid(n, strlen(n)+1, &s), n);
    return s;
}
static sepol_security_class_t cls(const char *n) {
    sepol_security_class_t c=0;
    check(!sepol_string_to_security_class(n, &c), n);
    return c;
}
static void allowed(sepol_security_id_t s, sepol_security_id_t t, const char *type, const char *perm) {
    sepol_security_class_t c=cls(type);
    sepol_access_vector_t v=0;
    struct sepol_av_decision dec={0};
    check(!sepol_string_to_av_perm(c, perm, &v), perm);
    check(!sepol_compute_av(s, t, c, v, &dec) && (dec.allowed & v) == v, perm);
}
int main(int argc, char **argv) {
    check(argc==2, "path");
    FILE *f=fopen(argv[1], "rb");
    check(f!=NULL, "policy");
    size_t n=1647401;
    char *data=malloc(n);
    check(data && fread(data,1,n,f)==n && fgetc(f)==EOF && !ferror(f), "size");
    fclose(f);
    check(!sepol_load_policy(data,n), "load");
    sepol_security_id_t domains[]={sid("u:r:init:s0"),sid("u:r:system_suspend:s0")};
    sepol_security_id_t exec=sid("u:object_r:system_suspend_exec:s0"), dst=0;
    check(!sepol_transition_sid(domains[0], exec, cls("process"), &dst)
          && dst==domains[1], "system_suspend");
    const char *paths[]={"/power/wake_lock","/power/wake_unlock"};
    for (int i=0;i<2;++i) {
        check(!sepol_genfs_sid("sysfs",paths[i],cls("file"),&dst)
              && dst==sid("u:object_r:sysfs_wake_lock:s0"), paths[i]);
        for (int j=0;j<2;++j) {
            allowed(domains[j],dst,"file","open");
            allowed(domains[j],dst,"file","write");
            if (j==1) allowed(domains[j],dst,"file","read");
        }
    }
    for (int j=0;j<2;++j) allowed(domains[j],domains[j],"capability2","block_suspend");
    puts("transition, genfs, open/write, service read and BLOCK_SUSPEND OK");
    return 0;
}
