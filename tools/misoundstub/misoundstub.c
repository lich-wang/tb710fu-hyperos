/*
 * Placeholder for Xiaomi's MiSound sound effect (uuid 5b8e36a5-144a-4c38-b1d7-0002a5d5c51b) on TB710FU
 * (tb710fu-hyperos #173).
 *
 * Xiaomi's 音质音效 app (com.miui.misound) drives Dolby through the Lenovo DAP and keeps a second, Xiaomi sound
 * effect (android.media.audiofx.MiSound with ro.vendor.audio.soundfx.type=mi) for its equalizer, its 音效选择
 * switch (Dolby / 小米音效 / off) and its headset settings. The Lenovo vendor has no MiSound library, so the
 * AudioEffect constructor throws and the app crashes on the next call. This library is that effect, minus the
 * processing: it keeps every parameter MiSound sets (int ids, {id, index} keys with decimal strings or byte
 * arrays) and returns it, with defaults for ones never set (0, or "0.0" for {id, index} keys), and never changes
 * the sound: process() copies (or adds) its input to its output unchanged. The values are shared by all
 * instances, as with one global engine.
 *
 * Loaded by the vendor effects HAL (android.hardware.audio.effect@7.0) through audio_effects.xml.
 * The structures below are the legacy effect ABI of AOSP system/audio_effect.h and
 * hardware/audio_effect.h (API 2.0 / library 3.0); the static asserts pin their arm64 layout.
 */
#include <errno.h>
#include <pthread.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <android/log.h>

#define TAG "tb_misoundstub"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, TAG, __VA_ARGS__)

typedef struct {
    uint32_t timeLow;
    uint16_t timeMid;
    uint16_t timeHiAndVersion;
    uint16_t clockSeq;
    uint8_t node[6];
} effect_uuid_t;

#define EFFECT_STRING_LEN_MAX 64
typedef struct {
    effect_uuid_t type;
    effect_uuid_t uuid;
    uint32_t apiVersion;
    uint32_t flags;
    uint16_t cpuLoad;
    uint16_t memoryUsage;
    char name[EFFECT_STRING_LEN_MAX];
    char implementor[EFFECT_STRING_LEN_MAX];
} effect_descriptor_t;

typedef struct {
    size_t frameCount;
    union {
        void *raw;
        float *f32;
        int32_t *s32;
        int16_t *s16;
        uint8_t *u8;
    };
} audio_buffer_t;

typedef int32_t (*buffer_function_t)(void *cookie, audio_buffer_t *buffer);
typedef struct {
    buffer_function_t getBuffer;
    buffer_function_t releaseBuffer;
    void *cookie;
} buffer_provider_t;

typedef struct {
    audio_buffer_t buffer;
    uint32_t samplingRate;
    uint32_t channels;
    buffer_provider_t bufferProvider;
    uint8_t format;
    uint8_t accessMode;
    uint16_t mask;
} buffer_config_t;

typedef struct {
    buffer_config_t inputCfg;
    buffer_config_t outputCfg;
} effect_config_t;

typedef struct {
    int32_t status;
    uint32_t psize;
    uint32_t vsize;
    char data[];
} effect_param_t;

typedef struct effect_interface_s **effect_handle_t;
struct effect_interface_s {
    int32_t (*process)(effect_handle_t self, audio_buffer_t *in, audio_buffer_t *out);
    int32_t (*command)(effect_handle_t self, uint32_t cmdCode, uint32_t cmdSize, void *pCmdData,
                       uint32_t *replySize, void *pReplyData);
    int32_t (*get_descriptor)(effect_handle_t self, effect_descriptor_t *pDescriptor);
    int32_t (*process_reverse)(effect_handle_t self, audio_buffer_t *in, audio_buffer_t *out);
};

typedef struct {
    uint32_t tag;
    uint32_t version;
    const char *name;
    const char *implementor;
    int32_t (*create_effect)(const effect_uuid_t *uuid, int32_t sessionId, int32_t ioId, effect_handle_t *pHandle);
    int32_t (*release_effect)(effect_handle_t handle);
    int32_t (*get_descriptor)(const effect_uuid_t *uuid, effect_descriptor_t *pDescriptor);
    int32_t (*create_effect_3_1)(const effect_uuid_t *uuid, int32_t sessionId, int32_t ioId, int32_t deviceId,
                                 effect_handle_t *pHandle);
} audio_effect_library_t;

_Static_assert(sizeof(effect_uuid_t) == 16, "effect_uuid_t");
_Static_assert(sizeof(effect_descriptor_t) == 172, "effect_descriptor_t");
_Static_assert(offsetof(effect_descriptor_t, name) == 44, "effect_descriptor_t.name");
_Static_assert(sizeof(audio_buffer_t) == 16, "audio_buffer_t");
_Static_assert(offsetof(buffer_config_t, bufferProvider) == 24, "buffer_config_t.bufferProvider");
_Static_assert(offsetof(buffer_config_t, format) == 48, "buffer_config_t.format");
_Static_assert(sizeof(buffer_config_t) == 56, "buffer_config_t");
_Static_assert(sizeof(effect_config_t) == 112, "effect_config_t");
_Static_assert(sizeof(effect_param_t) == 12, "effect_param_t");
_Static_assert(sizeof(audio_effect_library_t) == 56, "audio_effect_library_t");

#define EFFECT_MAKE_API_VERSION(M, m) (((M) << 16) | ((m) & 0xFFFF))
#define EFFECT_CONTROL_API_VERSION EFFECT_MAKE_API_VERSION(2, 0)
#define EFFECT_LIBRARY_API_VERSION EFFECT_MAKE_API_VERSION(3, 0)
#define AUDIO_EFFECT_LIBRARY_TAG ((('A') << 24) | (('E') << 16) | (('L') << 8) | ('T'))

enum {
    EFFECT_CMD_INIT, EFFECT_CMD_SET_CONFIG, EFFECT_CMD_RESET, EFFECT_CMD_ENABLE, EFFECT_CMD_DISABLE,
    EFFECT_CMD_SET_PARAM, EFFECT_CMD_SET_PARAM_DEFERRED, EFFECT_CMD_SET_PARAM_COMMIT, EFFECT_CMD_GET_PARAM,
    EFFECT_CMD_SET_DEVICE, EFFECT_CMD_SET_VOLUME, EFFECT_CMD_SET_AUDIO_MODE, EFFECT_CMD_SET_CONFIG_REVERSE,
    EFFECT_CMD_SET_INPUT_DEVICE, EFFECT_CMD_GET_CONFIG,
};
#define EFFECT_FLAG_TYPE_INSERT 0
#define EFFECT_FLAG_INSERT_LAST 16
#define EFFECT_BUFFER_ACCESS_WRITE 0
#define EFFECT_BUFFER_ACCESS_ACCUMULATE 2
#define AUDIO_FORMAT_PCM_16_BIT 1
#define AUDIO_FORMAT_PCM_FLOAT 5

static const effect_descriptor_t kDescriptor = {
    /* type and uuid: MiSound asks for type EFFECT_TYPE_NULL and this uuid */
    .type = {0x5b8e36a5, 0x144a, 0x4c38, 0xb1d7, {0x00, 0x02, 0xa5, 0xd5, 0xc5, 0x1b}},
    .uuid = {0x5b8e36a5, 0x144a, 0x4c38, 0xb1d7, {0x00, 0x02, 0xa5, 0xd5, 0xc5, 0x1b}},
    .apiVersion = EFFECT_CONTROL_API_VERSION,
    .flags = EFFECT_FLAG_TYPE_INSERT | EFFECT_FLAG_INSERT_LAST,
    .cpuLoad = 0,
    .memoryUsage = 0,
    .name = "MiSound (TB710FU placeholder, no processing)",
    .implementor = "tb710fu-hyperos",
};

#define MAX_ENTRIES 512
#define MAX_VALUE 4096 /* MiSound.setEarScanValues sends 512 floats */

/* shared by all instances */
typedef struct {
    uint32_t klen;
    uint8_t key[8];
    uint32_t vlen;
    uint8_t *value;
} entry_t;
static pthread_mutex_t gLock = PTHREAD_MUTEX_INITIALIZER;
static entry_t gStore[MAX_ENTRIES];
static size_t gCount;

static entry_t *find(const void *key, uint32_t klen) {
    for (size_t i = 0; i < gCount; i++) {
        if (gStore[i].klen == klen && memcmp(gStore[i].key, key, klen) == 0) return &gStore[i];
    }
    return NULL;
}

typedef struct {
    const struct effect_interface_s *itf;
    effect_config_t config;
    bool enabled;
} stub_t;

static size_t voffset(uint32_t psize) { return ((psize + 3) / 4) * 4; }

static int channel_count(uint32_t mask) { return __builtin_popcount(mask); }

static int32_t stub_process(effect_handle_t self, audio_buffer_t *in, audio_buffer_t *out) {
    stub_t *s = (stub_t *)self;
    if (s == NULL || in == NULL || out == NULL || in->raw == NULL || out->raw == NULL ||
        in->frameCount != out->frameCount) {
        return -EINVAL;
    }
    const buffer_config_t *ic = &s->config.inputCfg;
    size_t n = in->frameCount * (size_t)channel_count(ic->channels);
    bool acc = s->config.outputCfg.accessMode == EFFECT_BUFFER_ACCESS_ACCUMULATE;
    if (acc && out->raw == in->raw) return -EINVAL; /* adding a buffer to itself would double it */
    if (ic->format == AUDIO_FORMAT_PCM_FLOAT) {
        if (acc) {
            for (size_t i = 0; i < n; i++) out->f32[i] += in->f32[i];
        } else if (out->raw != in->raw) {
            memmove(out->raw, in->raw, n * sizeof(float));
        }
    } else if (ic->format == AUDIO_FORMAT_PCM_16_BIT) {
        if (acc) {
            for (size_t i = 0; i < n; i++) {
                int32_t v = out->s16[i] + in->s16[i];
                out->s16[i] = v > 32767 ? 32767 : v < -32768 ? -32768 : (int16_t)v;
            }
        } else if (out->raw != in->raw) {
            memmove(out->raw, in->raw, n * sizeof(int16_t));
        }
    } else {
        return -EINVAL;
    }
    return s->enabled ? 0 : -ENODATA;
}

static int32_t set_config(stub_t *s, const effect_config_t *c) {
    if (c->inputCfg.format != c->outputCfg.format || c->inputCfg.channels != c->outputCfg.channels ||
        c->inputCfg.samplingRate != c->outputCfg.samplingRate ||
        (c->inputCfg.format != AUDIO_FORMAT_PCM_FLOAT && c->inputCfg.format != AUDIO_FORMAT_PCM_16_BIT) ||
        (c->outputCfg.accessMode != EFFECT_BUFFER_ACCESS_WRITE &&
         c->outputCfg.accessMode != EFFECT_BUFFER_ACCESS_ACCUMULATE)) {
        return -EINVAL;
    }
    s->config = *c;
    return 0;
}

/* Keys are one int32 id or two ({id, index}); values 1..MAX_VALUE bytes. */
static bool key_ok(uint32_t psize) { return psize == sizeof(int32_t) || psize == 2 * sizeof(int32_t); }

static int32_t set_param(const effect_param_t *p, uint32_t cmdSize) {
    if (cmdSize < sizeof(effect_param_t) || !key_ok(p->psize) || p->vsize == 0 || p->vsize > MAX_VALUE ||
        cmdSize < sizeof(effect_param_t) + voffset(p->psize) + p->vsize) {
        return -EINVAL;
    }
    const uint8_t *value = (const uint8_t *)p->data + voffset(p->psize);
    int32_t status = 0;
    pthread_mutex_lock(&gLock);
    entry_t *e = find(p->data, p->psize);
    if (e == NULL && gCount >= MAX_ENTRIES) {
        status = -ENOSPC;
    } else {
        /* Allocate before anything is committed: a failure keeps an existing value and adds no entry. */
        uint8_t *v = realloc(e != NULL ? e->value : NULL, p->vsize);
        if (v == NULL) {
            status = -ENOMEM;
        } else {
            if (e == NULL) {
                e = &gStore[gCount++];
                e->klen = p->psize;
                memcpy(e->key, p->data, p->psize);
            }
            memcpy(v, value, p->vsize);
            e->value = v;
            e->vlen = p->vsize;
        }
    }
    pthread_mutex_unlock(&gLock);
    return status;
}

static int32_t get_param(const effect_param_t *p, uint32_t cmdSize, effect_param_t *r, uint32_t *replySize) {
    if (cmdSize < sizeof(effect_param_t) || !key_ok(p->psize) || p->vsize > MAX_VALUE ||
        cmdSize < sizeof(effect_param_t) + p->psize ||
        *replySize < sizeof(effect_param_t) + voffset(p->psize) + p->vsize) {
        return -EINVAL;
    }
    uint32_t psize = p->psize, vsize = p->vsize;
    memmove(r, p, sizeof(effect_param_t) + psize);
    uint8_t *value = (uint8_t *)r->data + voffset(psize);
    memset(value, 0, vsize);
    r->status = 0;
    pthread_mutex_lock(&gLock);
    const entry_t *e = find(r->data, psize);
    if (e != NULL) {
        if (e->vlen > vsize) {
            r->status = -EINVAL;
            r->vsize = 0;
        } else {
            memcpy(value, e->value, e->vlen);
            r->vsize = e->vlen;
        }
    } else if (psize == 2 * sizeof(int32_t)) {
        /* {id, index} values are read back as decimal strings (levels, gains, ear scan values) */
        if (vsize < 3) {
            r->status = -EINVAL;
            r->vsize = 0;
        } else {
            memcpy(value, "0.0", 3);
            r->vsize = 3;
        }
    } else {
        r->vsize = vsize; /* zeros: 0 for an int, an empty headset list for id 19 */
    }
    pthread_mutex_unlock(&gLock);
    *replySize = (uint32_t)(sizeof(effect_param_t) + voffset(psize) + r->vsize);
    return 0;
}

static int32_t reply_status(uint32_t *replySize, void *pReplyData, int32_t status) {
    if (replySize == NULL || pReplyData == NULL || *replySize < sizeof(int32_t)) return -EINVAL;
    *(int32_t *)pReplyData = status;
    *replySize = sizeof(int32_t);
    return 0;
}

static int32_t stub_command(effect_handle_t self, uint32_t cmdCode, uint32_t cmdSize, void *pCmdData,
                            uint32_t *replySize, void *pReplyData) {
    stub_t *s = (stub_t *)self;
    if (s == NULL) return -EINVAL;
    switch (cmdCode) {
    case EFFECT_CMD_INIT:
        return reply_status(replySize, pReplyData, 0);
    case EFFECT_CMD_SET_CONFIG:
        if (pCmdData == NULL || cmdSize != sizeof(effect_config_t)) return -EINVAL;
        return reply_status(replySize, pReplyData, set_config(s, (const effect_config_t *)pCmdData));
    case EFFECT_CMD_GET_CONFIG:
        if (replySize == NULL || pReplyData == NULL || *replySize < sizeof(effect_config_t)) return -EINVAL;
        memcpy(pReplyData, &s->config, sizeof(effect_config_t));
        *replySize = sizeof(effect_config_t);
        return 0;
    case EFFECT_CMD_RESET:
        return 0;
    case EFFECT_CMD_ENABLE:
    case EFFECT_CMD_DISABLE:
        s->enabled = cmdCode == EFFECT_CMD_ENABLE;
        return reply_status(replySize, pReplyData, 0);
    case EFFECT_CMD_SET_PARAM:
        if (pCmdData == NULL) return -EINVAL;
        return reply_status(replySize, pReplyData, set_param((const effect_param_t *)pCmdData, cmdSize));
    case EFFECT_CMD_GET_PARAM:
        if (pCmdData == NULL || replySize == NULL || pReplyData == NULL) return -EINVAL;
        return get_param((const effect_param_t *)pCmdData, cmdSize, (effect_param_t *)pReplyData, replySize);
    case EFFECT_CMD_SET_DEVICE:
    case EFFECT_CMD_SET_VOLUME:
    case EFFECT_CMD_SET_AUDIO_MODE:
    case EFFECT_CMD_SET_INPUT_DEVICE:
        /* SET_VOLUME only asks for a reply from volume-controlling effects; we are not one */
        if (replySize != NULL && pReplyData != NULL && *replySize >= sizeof(int32_t)) {
            return reply_status(replySize, pReplyData, 0);
        }
        return 0;
    default:
        return -EINVAL;
    }
}

static int32_t stub_get_descriptor(effect_handle_t self, effect_descriptor_t *d) {
    if (self == NULL || d == NULL) return -EINVAL;
    *d = kDescriptor;
    return 0;
}

static const struct effect_interface_s kInterface = {
    .process = stub_process,
    .command = stub_command,
    .get_descriptor = stub_get_descriptor,
    .process_reverse = NULL,
};

static int32_t lib_create(const effect_uuid_t *uuid, int32_t sessionId, int32_t ioId, effect_handle_t *pHandle) {
    if (uuid == NULL || pHandle == NULL || memcmp(uuid, &kDescriptor.uuid, sizeof(*uuid)) != 0) return -EINVAL;
    stub_t *s = calloc(1, sizeof(*s));
    if (s == NULL) return -ENOMEM;
    s->itf = &kInterface;
    s->config.inputCfg.format = AUDIO_FORMAT_PCM_FLOAT;
    s->config.inputCfg.channels = 3; /* stereo */
    s->config.inputCfg.samplingRate = 48000;
    s->config.outputCfg = s->config.inputCfg;
    *pHandle = (effect_handle_t)s;
    LOGI("create session %d io %d", sessionId, ioId);
    return 0;
}

static int32_t lib_release(effect_handle_t handle) {
    if (handle == NULL) return -EINVAL;
    free(handle);
    return 0;
}

static int32_t lib_get_descriptor(const effect_uuid_t *uuid, effect_descriptor_t *d) {
    if (uuid == NULL || d == NULL || memcmp(uuid, &kDescriptor.uuid, sizeof(*uuid)) != 0) return -EINVAL;
    *d = kDescriptor;
    return 0;
}

__attribute__((visibility("default"))) audio_effect_library_t AELI = {
    .tag = AUDIO_EFFECT_LIBRARY_TAG,
    .version = EFFECT_LIBRARY_API_VERSION,
    .name = "TB710FU MiSound placeholder",
    .implementor = "tb710fu-hyperos",
    .create_effect = lib_create,
    .release_effect = lib_release,
    .get_descriptor = lib_get_descriptor,
    .create_effect_3_1 = NULL,
};
