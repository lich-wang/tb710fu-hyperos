/*
 * micharge: vendor.xiaomi.hardware.micharge.IMiCharge/default for TB710FU (#207), only for charge protection.
 *
 * Xiaomi's Security Center turns "charge protection" on by writing smart_chg = (limit << 16) | 0x11 through
 * IMiCharge.setMiChargePath("smart_chg", value) (0x500011: stop at 80 %), and off with 0x10. On Xiaomi devices
 * the HAL writes that to the Xiaomi charger driver. The Lenovo vendor has neither; its own charge protection
 * (ZUXOS settings) runs in system_server and calls the Lenovo battery HAL:
 *   - setBatteryChargeDisabled(true) at the upper limit (the adapter keeps powering the tablet);
 *   - setBatteryProtectedLevel(100000 + low * 1000 + high), 95100 when off: the limit the charger firmware
 *     keeps by itself (Lenovo writes it for charging while powered off).
 *
 * This service does the same for the limit Security Center asks for: the firmware range [limit - 5, limit],
 * and charging disabled from the limit until the level is back at limit - 5. The level is read from the
 * Lenovo HAL whenever the kernel reports a power_supply change (the uevent socket is polled with EPOLLWAKEUP,
 * so the tablet stays awake until the change is handled) and at least once a minute. Off, or when this
 * service starts: charging enabled and the firmware range back to 95100.
 *
 * Bypass charging (#219): Security Center's "side road charge" (Settings → Battery → charging, shown when
 * persist.vendor.smart.bypass.plus is set) writes smart_chg = 0x401 when a game runs on the adapter above its
 * trigger level and 0x400 when it stops. This service then keeps charging disabled (the adapter powers the
 * tablet, the battery is left alone) until 0x400, or until the level falls to BYPASS_FLOOR (the adapter cannot
 * keep up), whatever the protection limit says.
 *
 * Every other IMiCharge call is answered the way the framework sees a missing service: a null string, -1,
 * a failed setter, isFunctionSupported false. smart_chg codes other than 0x11 / 0x10 / 0x401 / 0x400
 * (low-battery fast charge, outdoor, navigation...) are refused the same way. isFunctionSupported("smart_chg")
 * is true. getMiChargePath("smart_chg") returns the last protection code (bypass codes do not change it).
 *
 * Built with the Android NDK against libbinder_ndk and liblog only (see build.sh).
 */
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/binder_status.h>
#include <android/log.h>
#include <dlfcn.h>
#include <errno.h>
#include <linux/netlink.h>
#include <poll.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/eventfd.h>
#include <sys/socket.h>
#include <unistd.h>

#define TAG "TbMiCharge"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, TAG, __VA_ARGS__)

#define DESCRIPTOR "vendor.xiaomi.hardware.micharge.IMiCharge"
#define INSTANCE DESCRIPTOR "/default"
#define VERSION 2
#define HASH "f8886a701012d522ea9977256f52b3c47596963d"

#define TX_HASH 16777214
#define TX_VERSION 16777215

/* IMiCharge V2 transaction codes, from miui.util.IMiCharge (miui-framework, yupei OS4.0.14.0) */
enum {
    GET_MI_CHARGE_COMMON = 18,    /* (String name) -> String */
    IS_FUNCTION_SUPPORTED = 35,   /* (String name) -> boolean */
    SET_MI_CHARGE_COMMON = 43,    /* (String name, String value) -> int, 0 = done */
    SET_WIRELESS_REVERSE = 49,    /* (boolean) -> int */
};

#define SMART_CHG "smart_chg"
#define LOW_GAP 5

/* Lenovo battery HAL, vendor.lenovo.hardware.battery.IBattery V5 (ZUXOS 495 vendor) */
#define LENOVO_DESCRIPTOR "vendor.lenovo.hardware.battery.IBattery"
#define LENOVO_INSTANCE LENOVO_DESCRIPTOR "/default"
enum {
    L_SET_BATTERY_CHARGE_DISABLED = 4,   /* (boolean) -> boolean */
    L_SET_BATTERY_PROTECTED_LEVEL = 12,  /* (int) -> boolean */
    L_GET_BATTERY_CAPACITY = 48,         /* () -> int, percent */
};
#define PROTECTED_OFF 95100
#define BYPASS_FLOOR 20               /* bypass ends below this level: the adapter does not cover the load */

static atomic_int g_limit;            /* 0 = off, else the upper limit in percent */
static atomic_int g_bypass;           /* 1 while Security Center asks for bypass charging */
static char g_value[32] = "0x10";     /* last smart_chg value set, for getMiChargePath */
static pthread_mutex_t g_value_lock = PTHREAD_MUTEX_INITIALIZER;
static int g_wake = -1;               /* eventfd: tells the worker the limit changed */

/* ---------------------------------------------------------------- Lenovo HAL client */

typedef AIBinder *(*wait_fn)(const char *);
static wait_fn g_wait_service;
static AIBinder_Class *g_lenovo_class;
static AIBinder *g_lenovo;

static void *on_create(void *args) { return args; }
static void on_destroy(void *data) { (void)data; }

static binder_status_t lenovo_on_transact(AIBinder *b, transaction_code_t c, const AParcel *in, AParcel *out) {
    (void)b; (void)c; (void)in; (void)out;
    return STATUS_UNKNOWN_TRANSACTION;
}

static AIBinder *lenovo(void) {
    if (g_lenovo)
        return g_lenovo;
    AIBinder *b = g_wait_service(LENOVO_INSTANCE);
    if (!b)
        return NULL;
    if (!AIBinder_associateClass(b, g_lenovo_class)) {
        LOGE("%s: wrong interface", LENOVO_INSTANCE);
        AIBinder_decStrong(b);
        return NULL;
    }
    g_lenovo = b;
    return b;
}

/* One call with an optional int or bool argument; the reply's int or bool result in *result. */
enum arg { A_NONE, A_INT, A_BOOL };
static int lenovo_call(transaction_code_t code, enum arg kind, int32_t arg, int bool_result, int32_t *result) {
    AIBinder *b = lenovo();
    AParcel *in = NULL, *out = NULL;
    AStatus *status = NULL;
    int ok = -1;
    if (!b)
        return -1;
    if (AIBinder_prepareTransaction(b, &in) != STATUS_OK)
        goto done;
    if ((kind == A_INT && AParcel_writeInt32(in, arg) != STATUS_OK) ||
        (kind == A_BOOL && AParcel_writeBool(in, arg != 0) != STATUS_OK))
        goto done;
    if (AIBinder_transact(b, code, &in, &out, 0) != STATUS_OK) {
        /* a dead HAL is looked up again next time */
        AIBinder_decStrong(g_lenovo);
        g_lenovo = NULL;
        goto done;
    }
    if (AParcel_readStatusHeader(out, &status) != STATUS_OK || !AStatus_isOk(status))
        goto done;
    if (bool_result) {
        bool v = false;
        if (AParcel_readBool(out, &v) != STATUS_OK)
            goto done;
        *result = v;
    } else if (AParcel_readInt32(out, result) != STATUS_OK) {
        goto done;
    }
    ok = 0;
done:
    if (status)
        AStatus_delete(status);
    if (in)
        AParcel_delete(in);
    if (out)
        AParcel_delete(out);
    if (ok)
        LOGE("Lenovo battery HAL call %u failed", code);
    return ok;
}

/* a setter that answered false: the HAL refused it (its own log says why) */
static int lenovo_set(transaction_code_t code, enum arg kind, int32_t arg) {
    int32_t r = 0;
    if (lenovo_call(code, kind, arg, 1, &r))
        return -1;
    if (!r) {
        LOGE("Lenovo battery HAL call %u(%d) returned false", code, arg);
        return -1;
    }
    return 0;
}

static int set_charge_disabled(int disabled) {
    return lenovo_set(L_SET_BATTERY_CHARGE_DISABLED, A_BOOL, disabled);
}

static int set_protected_level(int32_t level) {
    return lenovo_set(L_SET_BATTERY_PROTECTED_LEVEL, A_INT, level);
}

static int capacity(void) {
    int32_t v = -1;
    return lenovo_call(L_GET_BATTERY_CAPACITY, A_NONE, 0, 0, &v) == 0 && v >= 0 && v <= 100 ? v : -1;
}

/* ---------------------------------------------------------------- worker */

static int open_uevent(void) {
    struct sockaddr_nl addr = {.nl_family = AF_NETLINK, .nl_groups = 1};
    int fd = socket(AF_NETLINK, SOCK_DGRAM | SOCK_CLOEXEC | SOCK_NONBLOCK, NETLINK_KOBJECT_UEVENT);
    if (fd < 0)
        return -1;
    if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}

/* Drain the socket; true when one of the events is a power_supply change. */
static int power_supply_event(int fd) {
    char buf[4096];
    int hit = 0;
    for (;;) {
        ssize_t n = recv(fd, buf, sizeof(buf) - 1, 0);
        if (n <= 0)
            return hit;
        buf[n] = 0;
        for (char *p = buf; p < buf + n; p += strlen(p) + 1)
            if (!strcmp(p, "SUBSYSTEM=power_supply"))
                hit = 1;
    }
}

static void *worker(void *unused) {
    (void)unused;
    int applied_limit = -1;   /* the limit the firmware range was last set for, -1 = unknown */
    int disabled = -1;        /* charging disabled by us, -1 = unknown */
    int unread = 0;           /* loops in a row the level could not be read during bypass */

    LOGI("started: charging allowed, firmware range reset until smart_chg is set");
    /* without epoll the loop still waits on the wake fd with poll(): no uevents, but never a busy loop */
    int ep = epoll_create1(EPOLL_CLOEXEC);
    struct epoll_event ev = {.events = EPOLLIN, .data.fd = g_wake};
    if (ep >= 0 && epoll_ctl(ep, EPOLL_CTL_ADD, g_wake, &ev) < 0) {
        LOGE("wake epoll: %s", strerror(errno));
        close(ep);
        ep = -1;
    }
    if (ep < 0)
        LOGE("no epoll (%s): checking once a minute only", strerror(errno));
    int uevent = ep >= 0 ? open_uevent() : -1;
    if (uevent >= 0) {
        struct epoll_event uev = {.events = EPOLLIN | EPOLLWAKEUP, .data.fd = uevent};
        if (epoll_ctl(ep, EPOLL_CTL_ADD, uevent, &uev) < 0)
            LOGE("uevent epoll: %s", strerror(errno));
    } else if (ep >= 0) {
        LOGE("uevent socket: %s; checking once a minute only", strerror(errno));
    }

    for (;;) {
        int limit = atomic_load(&g_limit);
        if (limit != applied_limit) {
            int32_t range = limit ? 100000 + (limit - LOW_GAP) * 1000 + limit : PROTECTED_OFF;
            if (set_protected_level(range) == 0) {
                LOGI("charge protection %s: firmware range %d", limit ? "on" : "off", range);
                applied_limit = limit;
            }
        }
        int want = 0;
        int bypass = atomic_load(&g_bypass);
        int level = (limit || bypass) ? capacity() : -1;
        unread = (bypass && level < 0) ? unread + 1 : 0;
        if (bypass && ((level >= 0 && level < BYPASS_FLOOR) || unread >= 3)) {
            /* the battery is running down under the load (or the level cannot be watched): charge again until
               Security Center asks anew */
            int one = 1;
            if (atomic_compare_exchange_strong(&g_bypass, &one, 0)) {
                if (level >= 0)
                    LOGI("level %d%% below %d%%: bypass charging ended", level, BYPASS_FLOOR);
                else
                    LOGI("level unreadable: bypass charging ended");
            }
            bypass = 0;
            unread = 0;
        }
        if (bypass) {
            want = 1;
            if (want != disabled)
                LOGI("bypass charging: battery charging stopped, adapter powers the tablet");
        } else if (limit) {
            if (level < 0)
                want = disabled > 0;      /* keep what we have until the level can be read */
            else if (level >= limit)
                want = 1;
            else if (level <= limit - LOW_GAP)
                want = 0;
            else
                want = disabled > 0;      /* between the two: keep the current state */
            if (want != disabled)
                LOGI("level %d%%, limit %d%%: charging %s", level, limit, want ? "stopped" : "allowed");
        }
        if (want != disabled && !want && !limit && disabled > 0)
            LOGI("charging allowed");
        if (want != disabled && set_charge_disabled(want) == 0)
            disabled = want;

        struct epoll_event got[2];
        /* every minute, and every 10 s while a HAL call is still failing or the level cannot be read in bypass */
        int timeout = (applied_limit == limit && disabled == want && !unread) ? 60000 : 10000;
        int n;
        if (ep >= 0) {
            n = epoll_wait(ep, got, 2, timeout);
            if (n < 0 && errno != EINTR) {
                LOGE("epoll_wait: %s; checking once a minute only", strerror(errno));
                close(ep);
                ep = -1;
            }
        } else {
            struct pollfd p = {.fd = g_wake, .events = POLLIN};
            n = poll(&p, 1, timeout);
            if (n > 0) {
                got[0].data.fd = g_wake;
                n = 1;
            } else if (n < 0 && errno != EINTR) {
                sleep(timeout / 1000);   /* the wake fd itself is broken: still never spin */
            }
        }
        for (int i = 0; i < n; i++) {
            if (got[i].data.fd == g_wake) {
                uint64_t v;
                read(g_wake, &v, sizeof(v));
            } else if (got[i].data.fd == uevent) {
                power_supply_event(uevent);
            }
        }
    }
    return NULL;
}

/* ---------------------------------------------------------------- IMiCharge */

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

static binder_status_t reply_bool(AParcel *out, bool v) {
    binder_status_t st = write_ok(out);
    return st != STATUS_OK ? st : AParcel_writeBool(out, v);
}

static binder_status_t reply_string(AParcel *out, const char *s) {
    binder_status_t st = write_ok(out);
    return st != STATUS_OK ? st : AParcel_writeString(out, s, s ? (int32_t)strlen(s) : -1);
}

static bool copy_string(void *data, int32_t length, char **buffer) {
    char *dst = data;
    if (length < 0 || length > 63) {
        *buffer = NULL;
        return length < 0;      /* null is fine, a long string is not ours */
    }
    *buffer = dst;
    return true;
}

/* Read a String into buf (64 bytes); "" for null. */
static binder_status_t read_string(const AParcel *in, char *buf) {
    buf[0] = 0;
    return AParcel_readString(in, buf, copy_string);
}

/* smart_chg: (limit << 16) | 0x11 turns the limit on, 0x10 turns protection off; 0x401 / 0x400 bypass on / off. */
static int set_smart_chg(const char *value) {
    char *end;
    errno = 0;
    long v = strtol(value, &end, 0);
    if (errno || end == value || *end || v < 0) {
        LOGE("smart_chg %s: not a number", value);
        return -1;
    }
    if (v == 0x401 || v == 0x400) {
        atomic_store(&g_bypass, v == 0x401);
        uint64_t one = 1;
        write(g_wake, &one, sizeof(one));
        LOGI("smart_chg %s: bypass charging %s", value, v == 0x401 ? "requested" : "off");
        return 0;
    }
    int limit;
    if ((v & 0xffff) == 0x10 && (v >> 16) == 0)
        limit = 0;
    else if ((v & 0xffff) == 0x11 && (v >> 16) >= 50 && (v >> 16) <= 100)
        limit = (v >> 16) == 100 ? 0 : (int)(v >> 16);
    else {
        LOGI("smart_chg %s: not supported", value);
        return -1;
    }
    /* value and limit together: two setters racing must not leave one's string with the other's limit */
    pthread_mutex_lock(&g_value_lock);
    snprintf(g_value, sizeof(g_value), "%s", value);
    atomic_store(&g_limit, limit);
    pthread_mutex_unlock(&g_value_lock);
    uint64_t one = 1;
    write(g_wake, &one, sizeof(one));
    LOGI("smart_chg %s: limit %d%%", value, limit);
    return 0;
}

static binder_status_t on_transact(AIBinder *binder, transaction_code_t code, const AParcel *in,
                                   AParcel *out) {
    (void)binder;
    char name[64], value[64], current[32];
    binder_status_t st;

    switch (code) {
    case TX_VERSION:
        return reply_int(out, VERSION);
    case TX_HASH:
        return reply_string(out, HASH);

    case SET_MI_CHARGE_COMMON:
        if ((st = read_string(in, name)) != STATUS_OK || (st = read_string(in, value)) != STATUS_OK)
            return st;
        return reply_int(out, strcmp(name, SMART_CHG) ? -1 : set_smart_chg(value));
    case GET_MI_CHARGE_COMMON:
        if ((st = read_string(in, name)) != STATUS_OK)
            return st;
        if (strcmp(name, SMART_CHG))
            return reply_string(out, NULL);
        pthread_mutex_lock(&g_value_lock);
        snprintf(current, sizeof(current), "%s", g_value);
        pthread_mutex_unlock(&g_value_lock);
        return reply_string(out, current);
    case IS_FUNCTION_SUPPORTED:
        if ((st = read_string(in, name)) != STATUS_OK)
            return st;
        return reply_bool(out, !strcmp(name, SMART_CHG));

    /* (#255) miui.util.IMiCharge reads these with getAidlValueInt and treats anything but 0 as true: -1 would show
     * wireless reverse charging and wireless firmware update in Settings. The tablet has none of them. */
    case 33:  /* isBatteryLifeFunctionSupported */
    case 34:  /* isDPConnected */
    case 36:  /* isUSB32 */
    case 37:  /* isWirelessChargingSupported */
    case 38:  /* isWiressFwUpdateSupported */
        return reply_int(out, 0);

    default:
        /* the replies of a missing service: getAidlValue -> null, getAidlValueInt -> -1 (except the boolean queries above), setters fail */
        if ((code >= 1 && code <= 32) || code == 51 || code == 53 || code == 55)
            return reply_string(out, NULL);
        if ((code >= 33 && code <= 50) || code == 52 || code == 54 || code == 56)
            return reply_int(out, -1);
        return STATUS_UNKNOWN_TRANSACTION;
    }
}

/* ---------------------------------------------------------------- main */

/* LLNDK functions that are not in the NDK headers; libbinder_ndk.so exports them to vendor code. */
typedef void (*mark_fn)(AIBinder *);
typedef binder_status_t (*add_fn)(AIBinder *, const char *);
typedef void (*pool_fn)(void);
typedef bool (*count_fn)(uint32_t);

static void *sym(void *lib, const char *name) {
    void *p = dlsym(lib, name);
    if (!p)
        LOGE("%s missing", name);
    return p;
}

int main(void) {
    void *lib = dlopen("libbinder_ndk.so", RTLD_NOW);
    if (!lib) {
        LOGE("%s", dlerror());
        return 1;
    }
    mark_fn mark_vintf = (mark_fn)sym(lib, "AIBinder_markVintfStability");
    add_fn add_service = (add_fn)sym(lib, "AServiceManager_addService");
    count_fn set_threads = (count_fn)sym(lib, "ABinderProcess_setThreadPoolMaxThreadCount");
    pool_fn start_pool = (pool_fn)sym(lib, "ABinderProcess_startThreadPool");
    pool_fn join_pool = (pool_fn)sym(lib, "ABinderProcess_joinThreadPool");
    g_wait_service = (wait_fn)sym(lib, "AServiceManager_waitForService");
    if (!mark_vintf || !add_service || !set_threads || !start_pool || !join_pool || !g_wait_service)
        return 1;

    g_wake = eventfd(0, EFD_CLOEXEC | EFD_NONBLOCK);
    if (g_wake < 0)
        return 1;
    g_lenovo_class = AIBinder_Class_define(LENOVO_DESCRIPTOR, on_create, on_destroy, lenovo_on_transact);
    AIBinder_Class *cls = AIBinder_Class_define(DESCRIPTOR, on_create, on_destroy, on_transact);
    AIBinder *binder = AIBinder_new(cls, NULL);
    if (!g_lenovo_class || !binder)
        return 1;

    /* the worker needs binder threads for its own calls to the Lenovo HAL */
    set_threads(1);
    start_pool();
    pthread_t t;
    if (pthread_create(&t, NULL, worker, NULL))
        return 1;

    mark_vintf(binder);
    binder_status_t st = add_service(binder, INSTANCE);
    if (st != STATUS_OK) {
        LOGE("addService %s failed: %d", INSTANCE, st);
        return 1;
    }
    join_pool();
    return 1;
}
