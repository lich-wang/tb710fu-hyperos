/*
 * touchstub: vendor.xiaomi.hw.touchfeature.ITouchFeature/default for TB710FU (#119).
 *
 * Xiaomi's framework sends the "double tap to wake" switch to its touch HAL: TouchWakeUpFeatureManager
 * calls ITouchFeature.setModeValue(touchId 0, TOUCH_DOUBLETAP_MODE 14, 1/0). The Lenovo vendor has no such
 * HAL; its touch driver takes the same switch through /proc/gesture_control, which only root can write.
 *
 * Game mode (#246): Security Center's game booster sends ITouchFeature.setTouchMode(TOUCH_GAME_MODE 0, 1/0).
 * The Lenovo driver's game mode is /proc/game_mode (0 / 1), which the ZUXOS ZuiModeManagerService writes when a
 * game starts / stops; init hands it to system, root here as well.
 *
 * This service implements ITouchFeature V1 for those two modes and answers every other call at once:
 *   - setModeValue(0, 14, v)  -> writes "1" / "0" to /proc/gesture_control, returns 0 (-1 on error)
 *   - setModeValue(0, 0, v)   -> writes "1" / "0" to /proc/game_mode
 *   - getModeCurValue(0, m)   -> the value read back from that node (-1 on error)
 *   - modeReset(0, m)         -> writes "0"
 *   - other setters           -> -1 (not supported)
 *   - other getters           -> 0, "" or four zeros (getModeValue: the Java client reads exactly 4 ints)
 *   - callbacks               -> accepted and never called
 *
 * Built with the Android NDK against libbinder_ndk only (see build.sh).
 */
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/binder_status.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define DESCRIPTOR "vendor.xiaomi.hw.touchfeature.ITouchFeature"
#define INSTANCE DESCRIPTOR "/default"
#define VERSION 1
#define HASH "734e11ac1aabda7e8d55c6a8d162630186d35915"

#define TX_HASH 16777214
#define TX_VERSION 16777215

/* ITouchFeature V1 transaction codes (vendor.xiaomi.hw.touchfeature-V1-ndk, yupei OS4.0.12.0) */
enum {
    GET_MODE_CUR_VALUE = 1,        /* (int touchId, int mode) -> int */
    GET_MODE_DEFAULT_VALUE = 2,    /* (int, int) -> int */
    GET_MODE_MAX_VALUE = 3,        /* (int, int) -> int */
    GET_MODE_MIN_VALUE = 4,        /* (int, int) -> int */
    GET_MODE_VALUE = 5,            /* (int, int) -> int[] */
    GET_TOUCH_EVENT = 6,           /* () -> String */
    MODE_RESET = 7,                /* (int, int) -> int */
    SET_MODE_LONG_VALUE = 8,       /* (int, int, int, int[]) -> int */
    SET_MODE_VALUE = 9,            /* (int, int, int) -> int */
    GET_MODE_CUR_VALUE_STRING = 10, /* (int, int) -> String */
    GET_MODE_WHITE_LIST = 11,      /* (int, int[]) -> String */
    REGISTER_CALLBACK = 12,        /* (int, ITouchFeatureCallback, String) -> int */
    UNREGISTER_CALLBACK = 13,      /* (int, ITouchFeatureCallback, String) -> int */
    SET_MODE_PACKAGE_NAME = 14,    /* (int, int, String) -> String */
};

#define TOUCH_DOUBLETAP_MODE 14
#define TOUCH_GAME_MODE 0
#define GESTURE_NODE "/proc/gesture_control"
#define GAME_NODE "/proc/game_mode"

/* The Lenovo driver node for a mode of touch 0, NULL when the mode is not supported. */
static const char *node_for(int32_t touch, int32_t mode) {
    if (touch != 0)
        return NULL;
    return mode == TOUCH_DOUBLETAP_MODE ? GESTURE_NODE : mode == TOUCH_GAME_MODE ? GAME_NODE : NULL;
}

static int read_node(const char *node) {
    char buf[8] = {0};
    int fd = open(node, O_RDONLY | O_CLOEXEC);
    if (fd < 0)
        return -1;
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0)
        return -1;
    return buf[0] == '1' ? 1 : buf[0] == '0' ? 0 : -1;
}

static int write_node(const char *node, int on) {
    int fd = open(node, O_WRONLY | O_CLOEXEC);
    if (fd < 0) {
        fprintf(stderr, "touchstub: open %s: %s\n", node, strerror(errno));
        return -1;
    }
    ssize_t n = write(fd, on ? "1" : "0", 1);
    int saved = errno;
    close(fd);
    if (n != 1) {
        fprintf(stderr, "touchstub: write %s: %s\n", node, strerror(saved));
        return -1;
    }
    return 0;
}

static void *on_create(void *args) { return args; }
static void on_destroy(void *data) { (void)data; }

static binder_status_t write_ok(AParcel *out) {
    AStatus *ok = AStatus_newOk();
    binder_status_t st = AParcel_writeStatusHeader(out, ok);
    AStatus_delete(ok);
    return st;
}

static binder_status_t reply_int(AParcel *out, int32_t v) {
    binder_status_t st = write_ok(out);
    return st != STATUS_OK ? st : AParcel_writeInt32(out, v);
}

static binder_status_t reply_string(AParcel *out) {
    binder_status_t st = write_ok(out);
    return st != STATUS_OK ? st : AParcel_writeString(out, "", 0);
}

static binder_status_t read_two(const AParcel *in, int32_t *touch, int32_t *mode) {
    binder_status_t st = AParcel_readInt32(in, touch);
    return st != STATUS_OK ? st : AParcel_readInt32(in, mode);
}

static binder_status_t on_transact(AIBinder *binder, transaction_code_t code, const AParcel *in,
                                   AParcel *out) {
    (void)binder;
    static const int32_t zeros[4];
    int32_t touch = 0, mode = 0, value = 0;
    binder_status_t st;

    switch (code) {
    case TX_VERSION:
        return reply_int(out, VERSION);
    case TX_HASH:
        if ((st = write_ok(out)) != STATUS_OK)
            return st;
        return AParcel_writeString(out, HASH, (int32_t)strlen(HASH));

    case SET_MODE_VALUE:
        if ((st = read_two(in, &touch, &mode)) != STATUS_OK || (st = AParcel_readInt32(in, &value)) != STATUS_OK)
            return st;
        return reply_int(out, node_for(touch, mode) ? write_node(node_for(touch, mode), value != 0) : -1);
    case MODE_RESET:
        if ((st = read_two(in, &touch, &mode)) != STATUS_OK)
            return st;
        return reply_int(out, node_for(touch, mode) ? write_node(node_for(touch, mode), 0) : -1);
    case GET_MODE_CUR_VALUE:
        if ((st = read_two(in, &touch, &mode)) != STATUS_OK)
            return st;
        return reply_int(out, node_for(touch, mode) ? read_node(node_for(touch, mode)) : 0);
    case GET_MODE_MAX_VALUE:
        if ((st = read_two(in, &touch, &mode)) != STATUS_OK)
            return st;
        return reply_int(out, node_for(touch, mode) ? 1 : 0);
    case GET_MODE_DEFAULT_VALUE:
    case GET_MODE_MIN_VALUE:
        return reply_int(out, 0);
    case GET_MODE_VALUE:
        if ((st = write_ok(out)) != STATUS_OK)
            return st;
        return AParcel_writeInt32Array(out, zeros, 4);
    case SET_MODE_LONG_VALUE:
        return reply_int(out, -1);
    case REGISTER_CALLBACK:
    case UNREGISTER_CALLBACK:
        return reply_int(out, 0);
    case GET_TOUCH_EVENT:
    case GET_MODE_CUR_VALUE_STRING:
    case GET_MODE_WHITE_LIST:
    case SET_MODE_PACKAGE_NAME:
        return reply_string(out);
    default:
        return STATUS_UNKNOWN_TRANSACTION;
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
        fprintf(stderr, "touchstub: %s missing\n", name);
    return p;
}

int main(void) {
    void *lib = dlopen("libbinder_ndk.so", RTLD_NOW);
    if (!lib) {
        fprintf(stderr, "touchstub: %s\n", dlerror());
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
    mark_vintf(binder);
    set_threads(0);
    binder_status_t st = add_service(binder, INSTANCE);
    if (st != STATUS_OK) {
        fprintf(stderr, "touchstub: addService %s failed: %d\n", INSTANCE, st);
        return 1;
    }
    join_pool();
    return 1;
}
