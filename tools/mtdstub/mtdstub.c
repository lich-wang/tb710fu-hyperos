/*
 * mtdstub: an empty vendor.xiaomi.hardware.aidl.mtdservice.IMTService/default for TB710FU (#89).
 *
 * Xiaomi's real service (/odm/bin/mtd) keeps device identities in Xiaomi TEE applications that the Lenovo
 * firmware does not have. Without any IMTService, Find Device (com.xiaomi.finddevice) loops forever in a
 * static initializer looking for the service once a second, which blocks every thread that reaches it and
 * fills the log with SELinux find denials.
 *
 * This service answers every call at once with "nothing": empty strings, -1, false, an empty int array,
 * a null result. Find Device then reads an empty FID, decides there is no TEE credential and uses the
 * software credential from the Xiaomi server (its own path for devices without the TEE applications).
 * Nothing is stored, no identity is invented.
 *
 * Every reply is a normal reply: Find Device only catches RemoteException, a service-specific error
 * would crash it.
 *
 * Built with the Android NDK against libbinder_ndk only (see build.sh).
 */
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/binder_status.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define DESCRIPTOR "vendor.xiaomi.hardware.aidl.mtdservice.IMTService"
#define INSTANCE DESCRIPTOR "/default"
#define VERSION 1
#define HASH "e1a602793ef05864eea41ae672080a12fde687bb"

/* AIDL meta transactions (FIRST_CALL_TRANSACTION + 16777213/16777214) */
#define TX_HASH 16777214
#define TX_VERSION 16777215

enum ret { R_NONE, R_STRING, R_INT, R_BOOL, R_INTS, R_RESULT };

/* IMTService V1, transaction code -> return type (from the client stub in Find Device 20.15.97) */
static enum ret ret_type(transaction_code_t code) {
    switch (code) {
    case 1: case 2: case 4: case 6: case 10: case 11: case 12: case 15:
    case 18: case 24: case 27: case 30:
        return R_STRING;
    case 5: case 7: case 8: case 9: case 13: case 16: case 17: case 20:
    case 21: case 22: case 23: case 25: case 28: case 29:
        return R_INT;
    case 3:
        return R_BOOL;
    case 14:
        return R_INTS;
    case 19:
        return R_RESULT;
    case 26:
        return R_NONE;
    default:
        return (enum ret)-1;
    }
}

static void *on_create(void *args) { return args; }
static void on_destroy(void *data) { (void)data; }

static binder_status_t write_ok(AParcel *out) {
    AStatus *ok = AStatus_newOk();
    binder_status_t st = AParcel_writeStatusHeader(out, ok);
    AStatus_delete(ok);
    return st;
}

static binder_status_t on_transact(AIBinder *binder, transaction_code_t code, const AParcel *in,
                                   AParcel *out) {
    (void)binder;
    (void)in;
    static const int32_t no_ints[1];
    binder_status_t st;

    if (code == TX_VERSION || code == TX_HASH) {
        if ((st = write_ok(out)) != STATUS_OK)
            return st;
        return code == TX_VERSION ? AParcel_writeInt32(out, VERSION)
                                  : AParcel_writeString(out, HASH, (int32_t)strlen(HASH));
    }
    enum ret r = ret_type(code);
    if ((int)r < 0)
        return STATUS_UNKNOWN_TRANSACTION;
    if ((st = write_ok(out)) != STATUS_OK)
        return st;
    switch (r) {
    case R_STRING:
        return AParcel_writeString(out, "", 0);
    case R_INT:
        return AParcel_writeInt32(out, -1);
    case R_BOOL:
        return AParcel_writeBool(out, false);
    case R_INTS:
        return AParcel_writeInt32Array(out, no_ints, 0);
    case R_RESULT:
        return AParcel_writeInt32(out, 0); /* null MTServiceResult */
    default:
        return STATUS_OK;
    }
}

/* LLNDK functions that are not in the NDK headers; libbinder_ndk.so exports them to vendor code. */
typedef void (*mark_fn)(AIBinder *);
typedef binder_status_t (*add_fn)(AIBinder *, const char *);
typedef void (*pool_fn)(void);
typedef bool (*count_fn)(uint32_t);

static void *sym(void *lib, const char *name) {
    void *p = dlsym(lib, name);
    if (!p)
        fprintf(stderr, "mtdstub: %s missing\n", name);
    return p;
}

int main(void) {
    void *lib = dlopen("libbinder_ndk.so", RTLD_NOW);
    if (!lib) {
        fprintf(stderr, "mtdstub: %s\n", dlerror());
        return 1;
    }
    mark_fn mark_vintf = (mark_fn)sym(lib, "AIBinder_markVintfStability");
    add_fn add_service = (add_fn)sym(lib, "AServiceManager_addService");
    count_fn set_threads = (count_fn)sym(lib, "ABinderProcess_setThreadPoolMaxThreadCount");
    pool_fn join_pool = (pool_fn)sym(lib, "ABinderProcess_joinThreadPool");
    if (!mark_vintf || !add_service || !set_threads || !join_pool)
        return 1;

    AIBinder_Class *cls = AIBinder_Class_define(DESCRIPTOR, on_create, on_destroy, on_transact);
    AIBinder *binder = AIBinder_new(cls, NULL);
    if (!binder)
        return 1;
    /* The service is declared in the vendor VINTF manifest and called from system apps. */
    mark_vintf(binder);
    set_threads(0);
    binder_status_t st = add_service(binder, INSTANCE);
    if (st != STATUS_OK) {
        fprintf(stderr, "mtdstub: addService %s failed: %d\n", INSTANCE, st);
        return 1;
    }
    join_pool();
    return 1;
}
