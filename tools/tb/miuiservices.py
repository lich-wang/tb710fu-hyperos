"""Patch miui-services.jar so the Xiaomi display settings drive the AOSP color pipeline instead of the missing
Xiaomi display kernel nodes: eye care → AOSP night display (#122), color temperature → a white-point matrix (#139).

The HyperOS displayfeature eye care needs the Xiaomi display kernel nodes and panel LUTs, which the Lenovo
vendor/kernel does not have. The Settings entries (screen_paper_mode / advanced_screen_paper_mode) keep their
Xiaomi UI; this patch makes DisplayFeatureManagerService mirror the blue-light filter into the AOSP night display
through ColorDisplayManager (ColorDisplayService applies it through the Lenovo display HAL). It follows what Xiaomi
asks setScreenEyeCare / setScreenEyeCareV4 for, not the eye care switch alone: with the effect limited to reading
apps the switch stays on while Xiaomi turns the effect on and off per app, and so must the night display (#214). The level (50..255)
is mapped linearly onto the device's own night display range (config_nightDisplayColorTemperatureMax..Min,
read at run time), so the left end of the slider is the least warm tint the device allows.

The mirror only runs once DisplayFeatureManagerService has seen PHASE_BOOT_COMPLETED, and runs once there: at
PHASE_SYSTEM_SERVICES_READY the first user has not been started yet, ColorDisplayService still has
mCurrentUser = UserHandle.USER_NULL, and writing the night display settings for that user throws
IllegalArgumentException ("Call does not support special user #-10000") in system_server — a reboot loop when
eye care was enabled. The boot-completed hook covers the "eye care was already on" case.

It also makes two Lenovo keyboard keys call their native HyperOS actions: the split-screen key (mapped to
KEYCODE_WINDOW, 171) calls launch_split_screen_to_left, and the maximize-window key (mapped to KEYCODE_FULLSCREEN, 325)
calls launch_app_full_window (the same action as Meta+Up). The ordinary keyboard-shortcut route cannot do this for a
meta-less key: KeyboardCombinationManagerStubImpl.interceptKey() returns early whenever metaState == 0 (#188).

Like the Xiaomi Camera patch, only the dex files go through apktool (no new tool); the jar is the original one
entry by entry with only the patched dex replaced (stored), then zipalign. The jar is not signed.
Color style (色彩: 生动 / 专业原色) needs nothing here: the Xiaomi displayfeature HAL (#101) passes it to MI-SF as
display color setting 258 / 257, which the Lenovo HWC applies (native gamut / color managed sRGB or P3).
Color temperature (screen_color_level 1 warm / 2 natural / 3 cool) goes through the Xiaomi display.mistcservice PCC,
which the Lenovo vendor does not have: it becomes a diagonal matrix at its own DisplayTransformManager level
(combined with night display and the rest by AOSP): a 6000 K / 7000 K Planckian white relative to 6500 K in linear
sRGB, normalized to max 1; natural removes it. A color picked on the Settings color wheel (screen_color_level =
0xFFRRGGBB, shown once the vendor sets ro.vendor.colorpick_adjust, #220) becomes a white point from that color: in
linear sRGB, normalized to max 1 (c), each channel 1 - 0.5 * (1 - c)^2 (#280). That puts the wheel's warm / cool
marks (Settings ScreenColorBitMapView WARM_RGB FFD4B8 / COOL_RGB B8D4FF) within about 0.04 of the 6000 K / 7000 K
presets, moves little near the center and reaches 0.5 at the rim. The Xiaomi intelligent color temperature switch (needs a color
sensor) is not handled.
Each patch is independent: when its anchors are missing or not unique (another Xiaomi version) it is skipped and the
others still apply; with none applied the jar stays as it is. framework.json says what was skipped and why.
"""
import hashlib, os, re, shutil, zipfile

from . import chromepreload, miuicamera
from .sources import SourceError

MARK = 'tb710fuSyncAospNightDisplay'
COLOR_MARK = 'tb710fuSyncColorTemperature'
COLOR_LEVEL = 0x7f        # DisplayTransformManager level of the color temperature matrix (AOSP uses 100..300)
CLASS = 'com/android/server/display/DisplayFeatureManagerService.smali'
HELPER = '''

# What Xiaomi last asked setScreenEyeCare / setScreenEyeCareV4 for: 0 nothing yet, 1 off, 2 on (#214).
.field private tb710fuEyeCareWanted:I

.method private tb710fuEyeCareRequested(Z)V
    .locals 1

    add-int/lit8 v0, p1, 0x1
    iput v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuEyeCareWanted:I
    invoke-direct {p0}, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuSyncAospNightDisplay()V
    return-void
.end method

.method private tb710fuSyncAospNightDisplay()V
    .locals 6

    # Before PHASE_BOOT_COMPLETED ColorDisplayService has no current user yet and writes as USER_NULL, which
    # SettingsProvider rejects (IllegalArgumentException) and takes system_server down with it.
    iget-boolean v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mBootCompleted:Z
    if-nez v0, :cond_tb_booted
    return-void
    :cond_tb_booted

    # Follow what Xiaomi asked for: with the effect limited to reading apps it is on only inside them, while the
    # eye care switch (screen_paper_mode_enabled) stays on. The switch only decides before the first request.
    iget v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuEyeCareWanted:I
    if-eqz v0, :cond_tb_setting
    const/4 v1, 0x1
    if-eq v0, v1, :cond_tb_off
    goto :cond_tb_on
    :cond_tb_setting

    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mResolver:Landroid/content/ContentResolver;

    const-string v1, "screen_paper_mode_enabled"
    const/4 v2, 0x0
    const/4 v3, -0x2
    invoke-static {v0, v1, v2, v3}, Landroid/provider/Settings$System;->getIntForUser(Landroid/content/ContentResolver;Ljava/lang/String;II)I
    move-result v0

    if-eqz v0, :cond_tb_off

    :cond_tb_on
    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mResolver:Landroid/content/ContentResolver;
    const-string v1, "screen_paper_texture_level"
    const/4 v2, -0x1
    const/4 v3, -0x2
    invoke-static {v0, v1, v2, v3}, Landroid/provider/Settings$System;->getIntForUser(Landroid/content/ContentResolver;Ljava/lang/String;II)I
    move-result v1
    if-gez v1, :cond_tb_level
    const-string v2, "screen_paper_texture_level_classic"
    const/4 v4, -0x1
    invoke-static {v0, v2, v4, v3}, Landroid/provider/Settings$System;->getIntForUser(Landroid/content/ContentResolver;Ljava/lang/String;II)I
    move-result v1
    :cond_tb_level
    if-gez v1, :cond_tb_level2
    const/16 v1, 0x5b
    :cond_tb_level2
    const/16 v2, 0x32
    if-ge v1, v2, :cond_tb_min
    move v1, v2
    :cond_tb_min
    const/16 v2, 0xff
    if-le v1, v2, :cond_tb_max
    move v1, v2
    :cond_tb_max
    add-int/lit8 v1, v1, -0x32

    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mContext:Landroid/content/Context;
    invoke-static {v0}, Landroid/hardware/display/ColorDisplayManager;->getMinimumColorTemperature(Landroid/content/Context;)I
    move-result v4
    invoke-static {v0}, Landroid/hardware/display/ColorDisplayManager;->getMaximumColorTemperature(Landroid/content/Context;)I
    move-result v5
    sub-int v3, v5, v4
    mul-int/2addr v3, v1
    div-int/lit16 v3, v3, 0xcd
    sub-int v2, v5, v3

    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mContext:Landroid/content/Context;
    const-class v1, Landroid/hardware/display/ColorDisplayManager;
    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/Class;)Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Landroid/hardware/display/ColorDisplayManager;
    const/4 v1, 0x1
    invoke-virtual {v0, v1}, Landroid/hardware/display/ColorDisplayManager;->setNightDisplayActivated(Z)Z
    invoke-virtual {v0, v2}, Landroid/hardware/display/ColorDisplayManager;->setNightDisplayColorTemperature(I)Z

    return-void

    :cond_tb_off
    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mContext:Landroid/content/Context;
    const-class v1, Landroid/hardware/display/ColorDisplayManager;
    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/Class;)Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Landroid/hardware/display/ColorDisplayManager;
    const/4 v1, 0x0
    invoke-virtual {v0, v1}, Landroid/hardware/display/ColorDisplayManager;->setNightDisplayActivated(Z)Z
    return-void
.end method

'''


COLOR_HELPER = '''

.method private tb710fuSyncColorTemperature()V
    .locals 6

    iget v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mColorSchemeCTLevel:I
    const/4 v5, 0x0
    const/4 v2, 0x1
    if-ne v0, v2, :cond_tb_ct_3
    const/16 v2, 0x10
    new-array v5, v2, [F
    fill-array-data v5, :array_tb_warm
    goto :goto_tb_ct
    :cond_tb_ct_3
    const/4 v2, 0x3
    if-ne v0, v2, :cond_tb_ct_custom
    const/16 v2, 0x10
    new-array v5, v2, [F
    fill-array-data v5, :array_tb_cool
    goto :goto_tb_ct
    :cond_tb_ct_custom
    invoke-static {v0}, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuCustomColorMatrix(I)[F
    move-result-object v5
    :goto_tb_ct

    const-class v0, Lcom/android/server/display/color/DisplayTransformManager;
    invoke-static {v0}, Lcom/android/server/LocalServices;->getService(Ljava/lang/Class;)Ljava/lang/Object;
    move-result-object v0
    if-eqz v0, :cond_tb_end
    check-cast v0, Lcom/android/server/display/color/DisplayTransformManager;
    const/16 v1, {level}
    invoke-virtual {v0, v1, v5}, Lcom/android/server/display/color/DisplayTransformManager;->setColorMatrix(I[F)V
    :cond_tb_end
    return-void

    :array_tb_warm
    .array-data 4
        1.0f
        0.0f
        0.0f
        0.0f
        0.0f
        0.9535f
        0.0f
        0.0f
        0.0f
        0.0f
        0.8827f
        0.0f
        0.0f
        0.0f
        0.0f
        1.0f
    .end array-data

    :array_tb_cool
    .array-data 4
        0.8998f
        0.0f
        0.0f
        0.0f
        0.0f
        0.9366f
        0.0f
        0.0f
        0.0f
        0.0f
        1.0f
        0.0f
        0.0f
        0.0f
        0.0f
        1.0f
    .end array-data
.end method

# Custom color (screen_color_level = 0xFFRRGGBB from the Settings color wheel, #220): the color in linear sRGB scaled
# to max 1 (c), each channel 1 - 0.5 * (1 - c)^2 (#280); null (no matrix) for anything else. Generated by d8 from
#     if ((level >>> 24) != 0xff) return null;
#     for i in 0..2: d = channel(i) / 255.0; out[5i] = d <= 0.04045 ? d / 12.92 : pow((d + 0.055) / 1.055, 2.4)
#     m = max(out[0], out[5], out[10]); if (m <= 0) return null; c = out[5i] / m; out[5i] = 1 - (1 - c) * (1 - c) * 0.5; out[15] = 1
#   (the last step hand-edited from the #220 version, which was max(0.3, c))
.method private static tb710fuCustomColorMatrix(I)[F
    .locals 14
    ushr-int/lit8 v0, p0, 0x18
    const/4 v1, 0x0
    const/16 v2, 0xff
    if-eq v0, v2, :cond_tb_cc_0
    return-object v1
    :cond_tb_cc_0
    const/16 v0, 0x10
    new-array v3, v0, [F
    const/4 v4, 0x0
    const-wide/16 v5, 0x0
    move v7, v4
    move-wide v8, v5
    :goto_tb_cc_0
    const/4 v10, 0x3
    if-ge v7, v10, :cond_tb_cc_2
    mul-int/lit8 v10, v7, 0x8
    rsub-int/lit8 v10, v10, 0x10
    shr-int v10, p0, v10
    and-int/2addr v10, v2
    int-to-double v10, v10
    const-wide v12, 0x406fe00000000000L    # 255.0
    div-double/2addr v10, v12
    const-wide v12, 0x3fa4b5dcc63f1412L    # 0.04045
    cmpg-double v12, v10, v12
    if-gtz v12, :cond_tb_cc_1
    const-wide v12, 0x4029d70a3d70a3d7L    # 12.92
    div-double/2addr v10, v12
    goto :goto_tb_cc_1
    :cond_tb_cc_1
    const-wide v12, 0x3fac28f5c28f5c29L    # 0.055
    add-double/2addr v10, v12
    const-wide v12, 0x3ff0e147ae147ae1L    # 1.055
    div-double/2addr v10, v12
    const-wide v12, 0x4003333333333333L    # 2.4
    invoke-static {v10, v11, v12, v13}, Ljava/lang/Math;->pow(DD)D
    move-result-wide v10
    :goto_tb_cc_1
    mul-int/lit8 v12, v7, 0x5
    double-to-float v13, v10
    aput v13, v3, v12
    invoke-static {v8, v9, v10, v11}, Ljava/lang/Math;->max(DD)D
    move-result-wide v8
    add-int/lit8 v7, v7, 0x1
    goto :goto_tb_cc_0
    :cond_tb_cc_2
    cmpg-double p0, v8, v5
    if-gtz p0, :cond_tb_cc_3
    return-object v1
    :cond_tb_cc_3
    :goto_tb_cc_2
    if-ge v4, v10, :cond_tb_cc_4
    mul-int/lit8 p0, v4, 0x5
    aget v0, v3, p0
    float-to-double v0, v0
    div-double/2addr v0, v8
    const-wide/high16 v5, 0x3ff0000000000000L    # 1.0
    sub-double v0, v5, v0
    mul-double/2addr v0, v0
    const-wide/high16 v11, 0x3fe0000000000000L    # 0.5
    mul-double/2addr v0, v11
    sub-double v0, v5, v0
    double-to-float v0, v0
    aput v0, v3, p0
    add-int/lit8 v4, v4, 0x1
    goto :goto_tb_cc_2
    :cond_tb_cc_4
    const/16 p0, 0xf
    const/high16 v0, 0x3f800000    # 1.0f
    aput v0, v3, p0
    return-object v3
.end method

'''.replace('{level}', hex(COLOR_LEVEL))


class Skip(Exception):
    """The anchors are not there: leave the jar as it is."""


SYNC_CALL = ('    invoke-direct {p0}, Lcom/android/server/display/DisplayFeatureManagerService;'
             '->tb710fuSyncAospNightDisplay()V\n')
# First thing in setScreenEyeCare(ZZ)V / setScreenEyeCareV4(ZZ)V, where p1 is the requested state: every caller
# (eye care switch, reading-app scope, game mode, schedule) goes through one of the two (#214).
REQUEST_CALL = ('    invoke-direct {p0, p1}, Lcom/android/server/display/DisplayFeatureManagerService;'
                '->tb710fuEyeCareRequested(Z)V\n')

# PHASE_BOOT_COMPLETED is the first point where the first user has been started, so ColorDisplayService knows which
# user to write for; sync there as well for a tablet that boots with eye care already enabled.
BOOT_COMPLETED_IPUT = re.compile(r'^    iput-boolean v\d+, p0, Lcom/android/server/display/'
                                 r'DisplayFeatureManagerService;->mBootCompleted:Z\n', re.M)


def patch_eyecare(smali):
    """Eye care → AOSP night display: the helpers, the request hook at the start of setScreenEyeCare(V4) and the
    PHASE_BOOT_COMPLETED sync. Skip when an anchor is missing or ambiguous."""
    if MARK in smali:
        raise Skip('已经有补丁标记')
    anchor = '.method private updatePaperMode(ZZ)V'
    if smali.count(anchor) != 1:
        raise Skip(f'{anchor} 有 {smali.count(anchor)} 处（应为 1）')
    if '.field private mBootCompleted:Z' not in smali and '.field private final mBootCompleted:Z' not in smali:
        raise Skip('没有字段 mBootCompleted:Z')
    boots = BOOT_COMPLETED_IPUT.findall(smali)
    if len(boots) != 1:
        raise Skip(f'mBootCompleted 的赋值点有 {len(boots)} 处（应为 1）')
    entries = []
    for name in ('setScreenEyeCare(ZZ)V', 'setScreenEyeCareV4(ZZ)V'):
        entry = re.compile(r'^\.method private ' + re.escape(name) + r'\n    \.locals \d+\n'
                           r'(?:    \.param p\d+[^\n]*\n(?:    \.end param\n)?)*', re.M)
        found = entry.findall(smali)
        if len(found) != 1:
            raise Skip(f'{name} 有 {len(found)} 处（应为 1）')
        entries.append(entry)
    smali = smali.replace(anchor, HELPER + anchor, 1)
    for entry in entries:
        smali = entry.sub(lambda m: m.group(0) + REQUEST_CALL, smali, count=1)
    return BOOT_COMPLETED_IPUT.sub(lambda m: m.group(0) + SYNC_CALL, smali)


COLOR_CALL = re.compile(r'^    invoke-direct \{p0, [pv]\d+\}, Lcom/android/server/display/DisplayFeatureManagerService;'
                        r'->handleScreenSchemeChange\(Z\)V\n', re.M)


def patch_color(smali):
    """Color temperature → AOSP matrix: the helper, called after every handleScreenSchemeChange (the settings
    observer, boot and user switch all go through it). Skip when an anchor is missing."""
    if COLOR_MARK in smali:
        raise Skip('已经有补丁标记')
    anchor = '.method private handleScreenSchemeChange(Z)V'
    if smali.count(anchor) != 1:
        raise Skip(f'{anchor} 有 {smali.count(anchor)} 处（应为 1）')
    for field in ('mColorSchemeCTLevel:I',):
        if f'.field private {field}' not in smali and f'.field private final {field}' not in smali:
            raise Skip(f'没有字段 {field}')
    if not COLOR_CALL.search(smali):
        raise Skip('找不到 handleScreenSchemeChange 的调用点')
    smali = smali.replace(anchor, COLOR_HELPER + anchor, 1)
    return COLOR_CALL.sub(lambda m: m.group(0) + '    invoke-direct {p0}, Lcom/android/server/display/'
                          'DisplayFeatureManagerService;->tb710fuSyncColorTemperature()V\n', smali)


# Color expert mode (#226, part of #220): yupei's Settings shows no 高级模式 entry (simplified color modes), but the 高级模式 page of
# com.xiaomi.misettings (miui.intent.action.SCREEN_EXPERT) is there and works: every R / G / B slider move calls
# setScreenEffect(26, value, cookie 1..3) and stores expert_data, without switching screen_optimize_mode. Mode 26 goes
# to the Xiaomi display HAL, which the Lenovo display stack does not apply. Hook setScreenEffectInternal (the binder
# call, setExpertScreenMode and the other internal callers all go through it): on mode 26 with cookie 1..3 remember
# the value and put diag(R, G, B) / 255 at its own DisplayTransformManager level (multiplied with the warm / cool
# matrix and night display by AOSP). After every handleScreenSchemeChange (boot, user switch) it is rebuilt from
# expert_data. Values outside 50..254 count as 255 (no change); hue, saturation, value, contrast and gamma are not
# handled. 恢复默认 (RestoreExpertPreference) sends a single setScreenEffect(26, 0, 9) and then writes the defaults
# straight into expert_data without further calls, so cookie 9 resets all three remembered channels to 255 (#228).
EXPERT_MARK = 'tb710fuSyncExpertRgb'
EXPERT_LEVEL = 0x7e
EXPERT_HELPER = '''.field private tb710fuExpertGain:[I

.method private tb710fuOnScreenEffect(III)V
    .locals 3

    const/16 v0, 0x1a
    if-ne p1, v0, :cond_tb_ret
    const/16 v0, 0x9
    if-ne p3, v0, :cond_tb_channel
    const/4 v0, 0x4
    new-array v0, v0, [I
    const/16 v1, 0xff
    const/4 v2, 0x1
    aput v1, v0, v2
    const/4 v2, 0x2
    aput v1, v0, v2
    const/4 v2, 0x3
    aput v1, v0, v2
    iput-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuExpertGain:[I
    invoke-direct {p0}, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuSyncExpertRgb()V
    return-void
    :cond_tb_channel
    const/4 v0, 0x1
    if-lt p3, v0, :cond_tb_ret
    const/4 v0, 0x3
    if-gt p3, v0, :cond_tb_ret
    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuExpertGain:[I
    if-nez v0, :cond_tb_have
    const/4 v1, 0x4
    new-array v0, v1, [I
    iput-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuExpertGain:[I
    :cond_tb_have
    aput p2, v0, p3
    invoke-direct {p0}, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuSyncExpertRgb()V
    :cond_tb_ret
    return-void
.end method

.method private tb710fuSyncExpertRgb()V
    .locals 7

    iget-object v0, p0, Lcom/android/server/display/DisplayFeatureManagerService;->mContext:Landroid/content/Context;
    invoke-direct {p0, v0}, Lcom/android/server/display/DisplayFeatureManagerService;->getExpertData(Landroid/content/Context;)Lcom/android/server/display/expertmode/ExpertData;
    move-result-object v6
    iget-object v4, p0, Lcom/android/server/display/DisplayFeatureManagerService;->tb710fuExpertGain:[I
    const/16 v2, 0x10
    new-array v5, v2, [F
    fill-array-data v5, :array_tb_expert_identity
    const/4 v3, 0x0
{gains}
    const/4 v5, 0x0
    if-eqz v3, :cond_tb_apply
    move-object v5, v0
    :cond_tb_apply
    const-class v0, Lcom/android/server/display/color/DisplayTransformManager;
    invoke-static {v0}, Lcom/android/server/LocalServices;->getService(Ljava/lang/Class;)Ljava/lang/Object;
    move-result-object v0
    if-eqz v0, :cond_tb_expert_end
    check-cast v0, Lcom/android/server/display/color/DisplayTransformManager;
    const/16 v1, {level}
    invoke-virtual {v0, v1, v5}, Lcom/android/server/display/color/DisplayTransformManager;->setColorMatrix(I[F)V
    :cond_tb_expert_end
    return-void

    :array_tb_expert_identity
    .array-data 4
        1.0f
        0.0f
        0.0f
        0.0f
        0.0f
        1.0f
        0.0f
        0.0f
        0.0f
        0.0f
        1.0f
        0.0f
        0.0f
        0.0f
        0.0f
        1.0f
    .end array-data
.end method

'''
# One channel: the last value set through mode 26 (cookie c), else expert_data; 50..254 scales the diagonal entry,
# anything else leaves it at 1.0.  v3 counts the scaled channels; v5 is the matrix, moved to v0 before the apply.
EXPERT_GAIN = '''    const/4 v1, {cookie}
    const/4 v2, 0x0
    if-eqz v4, :cond_tb_db_{cookie}
    aget v2, v4, v1
    :cond_tb_db_{cookie}
    if-nez v2, :cond_tb_got_{cookie}
    if-eqz v6, :cond_tb_got_{cookie}
    invoke-virtual {v6, v1}, Lcom/android/server/display/expertmode/ExpertData;->getByCookie(I)I
    move-result v2
    :cond_tb_got_{cookie}
    const/16 v1, 0x32
    if-lt v2, v1, :cond_tb_skip_{cookie}
    const/16 v1, 0xff
    if-ge v2, v1, :cond_tb_skip_{cookie}
    add-int/lit8 v3, v3, 0x1
    int-to-float v2, v2
    const/high16 v1, 0x437f0000
    div-float/2addr v2, v1
    const/16 v1, {index}
    aput v2, v5, v1
    :cond_tb_skip_{cookie}
'''
EXPERT_HELPER = EXPERT_HELPER.replace('{level}', hex(EXPERT_LEVEL)).replace('{gains}', ''.join(
    EXPERT_GAIN.replace('{cookie}', str(c)).replace('{index}', hex(i)) for c, i in ((1, 0), (2, 5), (3, 10)))
    + '    move-object v0, v5\n')
EXPERT_ENTRY = re.compile(r'^\.method private setScreenEffectInternal\(III\)V\n    \.locals \d+\n'
                          r'(?:    \.param p\d+, .*\n)*', re.M)


def patch_expert(smali):
    """Color expert mode R / G / B (mode 26, cookies 1..3) → its own AOSP display matrix level."""
    if EXPERT_MARK in smali:
        raise Skip('已经有补丁标记')
    for field in ('mContext:Landroid/content/Context;',):
        if f'.field private {field}' not in smali and f'.field private final {field}' not in smali:
            raise Skip(f'没有字段 {field}')
    getter = ('.method private getExpertData(Landroid/content/Context;)'
              'Lcom/android/server/display/expertmode/ExpertData;')
    if smali.count(getter) != 1:
        raise Skip(f'{getter} 有 {smali.count(getter)} 处（应为 1）')
    if len(EXPERT_ENTRY.findall(smali)) != 1:
        raise Skip(f'setScreenEffectInternal(III)V 有 {len(EXPERT_ENTRY.findall(smali))} 处（应为 1）')
    if not COLOR_CALL.search(smali):
        raise Skip('找不到 handleScreenSchemeChange 的调用点')
    smali = EXPERT_ENTRY.sub(lambda m: m.group(0) + '    invoke-direct {p0, p1, p2, p3}, Lcom/android/server/display/'
                             'DisplayFeatureManagerService;->tb710fuOnScreenEffect(III)V\n', smali, count=1)
    smali = COLOR_CALL.sub(lambda m: m.group(0) + '    invoke-direct {p0}, Lcom/android/server/display/'
                           'DisplayFeatureManagerService;->tb710fuSyncExpertRgb()V\n', smali)
    return smali.replace(getter, EXPERT_HELPER + getter, 1)


PATCHES = (('eyecare', MARK, patch_eyecare), ('color', COLOR_MARK, patch_color), ('expert', EXPERT_MARK, patch_expert))

# Keyboard split-screen and maximize-window keys (#188).  A meta-less rule in miuishortcuts.xml can never work: the
# stock KeyboardCombinationManagerStubImpl.interceptKey() returns early whenever metaState == 0, and on this tablet
# system_server's getResources() still selected the OEM android.miui.overlay copy of miuishortcuts.xml instead of our
# RRO.  Patch the manager directly: the Lenovo keylayout maps 0x0c0395 to KEYCODE_WINDOW (171) and 0x0c0394 to
# KEYCODE_FULLSCREEN (325); the helper calls the same native actions as Meta+Left and Meta+Up.
KEYBOARD_CLASS = 'com/android/server/input/KeyboardCombinationManagerStubImpl.smali'
KEYBOARD_MARK = 'tb710fuHandleKeyboardKey'
KEYBOARD_ANCHOR = '.method public interceptKey(Landroid/view/KeyEvent;)Z\n    .locals 9\n'
KEYBOARD_COND0 = ('    :cond_0\n'
                  '    invoke-virtual {p1}, Landroid/view/KeyEvent;->getKeyCode()I\n')
KEYBOARD_HELPER = '''

.method private tb710fuHandleKeyboardKey(Landroid/view/KeyEvent;)Z
    .locals 5

    invoke-virtual {p1}, Landroid/view/KeyEvent;->getKeyCode()I
    move-result v0
    const/16 v1, 0xab
    if-ne v0, v1, :cond_tb_kk_not_split
    const-string v2, "launch_split_screen_to_left"
    const-string v3, "0+171"
    goto :cond_tb_kk_action

    :cond_tb_kk_not_split
    const/16 v1, 0x145
    if-ne v0, v1, :cond_tb_kk_not_key
    const-string v2, "launch_app_full_window"
    const-string v3, "0+325"
    goto :cond_tb_kk_action

    :cond_tb_kk_not_key
    const/4 v0, 0x0
    return v0

    :cond_tb_kk_action
    invoke-virtual {p1}, Landroid/view/KeyEvent;->getAction()I
    move-result v0
    if-nez v0, :cond_tb_kk_consumed

    invoke-virtual {p1}, Landroid/view/KeyEvent;->getRepeatCount()I
    move-result v0
    if-nez v0, :cond_tb_kk_consumed

    new-instance v0, Landroid/os/Bundle;
    invoke-direct {v0}, Landroid/os/Bundle;-><init>()V
    iget-object v1, p0, Lcom/android/server/input/KeyboardCombinationManagerStubImpl;->mContext:Landroid/content/Context;
    invoke-static {v1}, Lcom/miui/server/input/util/ShortCutActionsUtils;->getInstance(Landroid/content/Context;)Lcom/miui/server/input/util/ShortCutActionsUtils;
    move-result-object v1
    const/4 v4, 0x0
    invoke-virtual {v1, v2, v3, v0, v4}, Lcom/miui/server/input/util/ShortCutActionsUtils;->triggerFunction(Ljava/lang/String;Ljava/lang/String;Landroid/os/Bundle;Z)Z

    :cond_tb_kk_consumed
    const/4 v0, 0x1
    return v0
.end method

'''


def patch_keyboardkeys(smali):
    """Make KEYCODE_WINDOW and KEYCODE_FULLSCREEN trigger HyperOS's native split-screen / full-window actions."""
    if KEYBOARD_MARK in smali:
        raise Skip('已经有补丁标记')
    if smali.count(KEYBOARD_ANCHOR) != 1:
        raise Skip(f'interceptKey 的锚点有 {smali.count(KEYBOARD_ANCHOR)} 处（应为 1）')
    if smali.count(KEYBOARD_COND0) != 1:
        raise Skip(f'interceptKey 的 cond_0 锚点有 {smali.count(KEYBOARD_COND0)} 处（应为 1）')
    smali = smali.replace(KEYBOARD_ANCHOR, KEYBOARD_HELPER + KEYBOARD_ANCHOR, 1)
    smali = smali.replace(KEYBOARD_COND0,
                          '    :cond_0\n'
                          '    invoke-direct {p0, p1}, Lcom/android/server/input/'
                          'KeyboardCombinationManagerStubImpl;->tb710fuHandleKeyboardKey(Landroid/view/KeyEvent;)Z\n'
                          '    move-result v0\n'
                          '    if-eqz v0, :cond_tb_kk_continue\n'
                          '    const/4 v0, 0x1\n'
                          '    return v0\n'
                          '    :cond_tb_kk_continue\n'
                          '    invoke-virtual {p1}, Landroid/view/KeyEvent;->getKeyCode()I\n', 1)
    return smali


def patch_smali(smali):
    """Apply every patch whose anchors are there; returns (text, applied names, {skipped name: reason})."""
    applied, skipped = [], {}
    for name, _, fn in PATCHES:
        try:
            smali = fn(smali)
            applied.append(name)
        except Skip as e:
            skipped[name] = str(e)
    return smali, applied, skipped


def build(jar, out_jar, work, chrome_directory=None):
    """Patched copy of jar at out_jar; returns what happened (for framework.json). out_jar is only written when
    patched. The work directory is removed afterwards, also on failure."""
    src_sha = hashlib.sha256(open(jar, 'rb').read()).hexdigest()
    res = {'patched': False, 'source_sha256': src_sha, 'applied': [], 'skipped': {}}
    t = miuicamera.tools()
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    try:
        with zipfile.ZipFile(jar) as z:
            names = z.namelist()
            if len(set(names)) != len(names):
                raise SourceError('miui-services.jar 里有重名的条目：不打补丁')
            dexes = [n for n in names if re.fullmatch(r'classes\d*\.dex', n)]
            dex_jar = os.path.join(work, 'dex-only.jar')
            with zipfile.ZipFile(dex_jar, 'w', zipfile.ZIP_DEFLATED) as d:
                for n in dexes:
                    d.writestr(n, z.read(n))
        dec = os.path.join(work, 'decoded')
        miuicamera.run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_jar], 'apktool 解包 miui-services 的 dex')
        def class_hits(rel):
            return sorted(os.path.relpath(os.path.join(r, rel), dec) for r in
                          (os.path.join(dec, d) for d in os.listdir(dec)
                           if d == 'smali' or d.startswith('smali_'))
                          if os.path.isfile(os.path.join(r, rel)))

        hits = class_hits(CLASS)
        if len(hits) != 1:
            if chrome_directory:
                raise SourceError('Chrome 预装：miui-services 的主补丁类缺失或不唯一')
            res['reason'] = f'{CLASS} 有 {len(hits)} 份（应为 1）'
            return res
        cls = os.path.join(dec, hits[0])
        text, res['applied'], res['skipped'] = patch_smali(open(cls, encoding='utf-8').read())
        kb_hits = class_hits(KEYBOARD_CLASS)
        ktext = None
        if len(kb_hits) != 1 or miuicamera._dex_of(kb_hits[0]) != miuicamera._dex_of(hits[0]):
            res['skipped']['keyboardkeys'] = f'{KEYBOARD_CLASS} 有 {len(kb_hits)} 份，或与 {CLASS} 不在同一个 dex'
        else:
            try:
                kpath = os.path.join(dec, kb_hits[0])
                ktext = patch_keyboardkeys(open(kpath, encoding='utf-8').read())
                res['applied'].append('keyboardkeys')
            except Skip as e:
                res['skipped']['keyboardkeys'] = str(e)
        if chrome_directory:
            pre_hits = class_hits(chromepreload.CLASS)
            if len(pre_hits) != 1 or miuicamera._dex_of(pre_hits[0]) != miuicamera._dex_of(hits[0]):
                raise SourceError('Chrome 预装：平台预装类缺失、不唯一或不在已核对的同一 dex，停止构建')
            pre_path = os.path.join(dec, pre_hits[0])
            pre_text = chromepreload.patch(open(pre_path, encoding='utf-8').read(), chrome_directory)
            open(pre_path, 'w', encoding='utf-8').write(pre_text)
            res['applied'].append('chrome-preinstall')
            res['chrome_preinstall'] = {'strategy': chromepreload.STRATEGY,
                                       'source': '/product/' + chrome_directory, 'target': '/data/app/'}
        if not res['applied']:
            res['reason'] = '；'.join(f'{k}：{v}' for k, v in res['skipped'].items())
            return res
        open(cls, 'w', encoding='utf-8').write(text)
        if ktext is not None:
            open(kpath, 'w', encoding='utf-8').write(ktext)
        rebuilt = os.path.join(work, 'rebuilt.jar')
        miuicamera.run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包 miui-services 的 dex')
        dex = miuicamera._dex_of(hits[0])
        with zipfile.ZipFile(rebuilt) as r:
            new = r.read(dex)
        for name, mark, _ in PATCHES:
            if name in res['applied'] and mark.encode() not in new:
                raise SourceError(f'miui-services：重新打包后的 dex 里没有 {name} 的补丁标记')
        if 'keyboardkeys' in res['applied'] and KEYBOARD_MARK.encode() not in new:
            raise SourceError('miui-services：重新打包后的 dex 里没有 keyboardkeys 的补丁标记')
        if chrome_directory and (chromepreload.MARK.encode() not in new or
                                 ('/product/' + chrome_directory).encode() not in new):
            raise SourceError('miui-services：重新打包后的 dex 里没有 Chrome 预装标记或路径')
        unaligned = os.path.join(work, 'unaligned.jar')
        miuicamera.repack(jar, unaligned, {dex: new}, drop=None, label='miui-services')
        aligned = os.path.join(work, 'aligned.jar')
        miuicamera.run([t['zipalign'], '-f', '-p', '4', unaligned, aligned], 'zipalign')
        with zipfile.ZipFile(jar) as z, zipfile.ZipFile(aligned) as g:
            if g.namelist() != z.namelist() or g.testzip() is not None:
                raise SourceError('miui-services：重新打包后的条目和原 jar 对不上（或校验和不对）')
            changed = [n for n in names if z.getinfo(n).CRC != g.getinfo(n).CRC]
            if changed != [dex]:
                raise SourceError(f'miui-services：内容变了的条目是 {changed}，应只有 {dex}')
        shutil.copyfile(aligned, out_jar)
        res.update(patched=True, dex=dex, output_sha256=hashlib.sha256(open(out_jar, 'rb').read()).hexdigest(),
                   tools=miuicamera.versions(t))
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)
