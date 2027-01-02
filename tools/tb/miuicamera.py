"""Xiaomi Camera (MiuiCamera.apk) camera compatibility fixes for the Lenovo HAL.

Xiaomi Camera finds its cameras through a role table (role id -> camera id) that it fills only from Xiaomi's vendor
tags com.xiaomi.cameraid.role.cameraIds / .cameraId. The Lenovo CamX HAL does not publish them, so every camera gets
role -1, the front role (1) resolves to camera -1 and the front camera never opens ("无法连接到相机"). The HAL itself
is fine: camera 0 is the main back camera (txd_ov13b10) and camera 1 the front one (lce_gc13a2).

The two front-camera edits (#48) to the official APK, both located by stable anchors (log strings, unobfuscated class names), never by the
obfuscated class names, and refused when an anchor is missing or ambiguous:

  1. role table: where the role adapter fills its SparseIntArray table (the method that logs "All available camera
     ids"), add, just before the synchronized block ends, "role 1 -> camera 1" and "role 0 -> camera 0" when those
     roles are missing. A HAL that does publish the tags keeps its own values; the accessors stay unchanged.
  2. MIVILutSaver.testPermission(): its write test into Xiaomi's persist layout always fails on the Lenovo persist
     (which must not be written) and shows "权限受限，请联系研发". The single call is replaced by "true".

The rear macro camera (#169): camera 2 (kc_gc02m1, 2 MP fixed focus) gets no role either, and Xiaomi Camera shows
its "微距模式" switch only when the device feature class says so. Two more edits:

  3. role table: after the roles above, a call to a small added class (tb710fu.MiuiCameraRoles) that maps the
     standalone macro role (22) to the camera left without a role (role -1, camera 2 on TB710FU) when the HAL
     publishes no role 22. With the switch on, the existing "not support aux camera" path then opens role 22.
  4. feature class of this device (com.mi.device.Yupei, the class name is obfuscated: found by decoding it) gets
     y3() = true ("isSupportProSAT" in the app's own annotations), the flag that shows the macro switch (photo,
     video and the other modes the app allows) and stops 22 being treated as a Xiaomi-only id. Like the still-photo
     patch it depends on obfuscated names, so it is applied only to the verified 6.6.000820.0 primary dex.

Unlike the front-camera edits, the still-photo patch uses obfuscated class names and the register
allocation of 6.6.000820.0. It is applied only when the primary dex SHA-256 matches that version.
On TB710FU it selects single-camera portrait and disables both unsupported Xiaomi still pipelines:
MIVI2 waits for a vendor final image, and its older parallel fallback requires a native postprocessor.
The app can capture full-sized JPEGs through its standard ShotStill path when both are disabled.

The beauty-panel crash (#213) has the same origin: the Lenovo HAL publishes no Xiaomi beauty-version vendor tag,
so the app falls back to the legacy beauty item type "1" that this version's FragmentBeauty no longer handles
("unknown beauty type"). patch_beauty_crash() makes the missing tag report the oldest modern beauty version (3),
maps the legacy item factory to type "2" as a fallback, makes the panel skip unsupported types instead of
throwing, and gives a panel left without any page (the front camera's) the modern beauty page. Also limited to the verified primary dex.

Only the dex files go through apktool (see build()); the APK is the original one entry by entry with the patched
dex swapped in, zip-aligned and signed with the AOSP test key (tools/apksign/, see tools/THIRD_PARTY.md); its
prebuilt oat/ (compiled against the original dex) is dropped by the caller.
Needs Java, apktool, zipalign and apksigner (Android SDK build-tools).
"""
import glob, hashlib, os, re, shutil, subprocess, sys, zipfile, zlib

from .sources import TOOLS, SourceError

ROLE_TAG = 'Camera2CompatAdapterRole'
ROLE_ANCHOR = 'All available camera ids'
LUT_CALL = 'Lcom/xiaomi/camera/mivi/filter/MIVILutSaver;->testPermission()Z'
KEY_DIR = os.path.join(TOOLS, 'apksign')
# The roles filled in. On TB710FU the role id equals the camera id (verified on the device: CAM_START_DEV of each
# sensor), which the generated code relies on (it puts the same register as key and value).
ROLES = (1, 0)
MARK = '# tb710fu (#48)'
# role 22 = standalone macro (the app's getStandaloneMacroCameraId reads 22, then 24); see MACRO_HELPER_SMALI
MACRO_ROLE = 22
MACRO_HELPER = 'Ltb710fu/MiuiCameraRoles;'
MACRO_HELPER_CALL = f'invoke-static {{%s}}, {MACRO_HELPER}->macro(Landroid/util/SparseIntArray;)V'
MACRO_HELPER_SMALI = f'''.class public final {MACRO_HELPER}
.super Ljava/lang/Object;
.source "tb710fu"

# tb710fu (#169): the Lenovo HAL publishes no Xiaomi role tags, so the rear macro camera (camera 2) lands on role -1
# (the role adapter puts "role -> camera" for every camera, -1 when the camera has no role). Map the macro role to it
# unless the HAL gave role {MACRO_ROLE} itself, and only when that camera is not already the main (0) or front (1) one.
.method public static macro(Landroid/util/SparseIntArray;)V
    .locals 3

    const/16 v0, {MACRO_ROLE:#x}
    invoke-virtual {{p0, v0}}, Landroid/util/SparseIntArray;->indexOfKey(I)I
    move-result v1
    if-gez v1, :done

    const/4 v1, -0x1
    const/4 v2, -0x2
    invoke-virtual {{p0, v1, v2}}, Landroid/util/SparseIntArray;->get(II)I
    move-result v1
    if-ltz v1, :done

    const/4 v2, 0x0
    invoke-virtual {{p0, v2, v1}}, Landroid/util/SparseIntArray;->get(II)I
    move-result v2
    if-eq v2, v1, :done

    const/4 v2, 0x1
    invoke-virtual {{p0, v2, v1}}, Landroid/util/SparseIntArray;->get(II)I
    move-result v2
    if-eq v2, v1, :done

    invoke-virtual {{p0, v0, v1}}, Landroid/util/SparseIntArray;->put(II)V

    :done
    return-void
.end method
'''


def _methods(text):
    """(start, end) character spans of every .method ... .end method block."""
    return [(m.start(), m.end()) for m in re.finditer(r'^\.method .*?^\.end method$', text, re.M | re.S)]


def patch_role_table(text):
    """Return the role adapter smali with the missing roles filled in, or None when this file is not the adapter.

    >>> src = '''.class public final Lr6/e;
    ... .field public volatile h:Landroid/util/SparseIntArray;
    ... .method public final a(Z)V
    ...     .locals 12
    ...     const-string v0, "Camera2CompatAdapterRole"
    ...     const-string v0, "All available camera ids: "
    ...     monitor-enter p0
    ...     iput-object v0, p0, Lr6/e;->h:Landroid/util/SparseIntArray;
    ...     :cond_8
    ...     monitor-exit p0
    ...     return-void
    ... .end method'''
    >>> out = patch_role_table(src)
    >>> '.locals 14' in out and 'indexOfKey' in out and out.index('indexOfKey') < out.index('monitor-exit p0')
    True
    >>> out.index('const/4 v13, 0x0') < out.index('MiuiCameraRoles;->macro') < out.index('monitor-exit p0')
    True
    >>> patch_role_table(out) == out       # already patched: unchanged
    True
    >>> patch_role_table('.class public final La;') is None
    True
    """
    if ROLE_TAG not in text or ROLE_ANCHOR not in text:
        return None
    if MARK in text:
        return text
    cls = re.search(r'^\.class .*?(L[^;\s]+;)\s*$', text, re.M).group(1)
    hits = []
    for s, e in _methods(text):
        body = text[s:e]
        if ROLE_ANCHOR not in body:
            continue
        puts = list(re.finditer(r'^\s*iput-object v\d+, p0, %s->(\w+):Landroid/util/SparseIntArray;\s*$'
                                % re.escape(cls), body, re.M))
        if not puts:
            continue
        if len({m.group(1) for m in puts}) != 1:
            raise SourceError('小米相机：角色表方法里给多个 SparseIntArray 字段赋值（'
                              + '、'.join(sorted({m.group(1) for m in puts})) + '），认不出哪个是角色表：不打补丁')
        put = puts[-1]
        ex = re.search(r'^(\s*)monitor-exit p0\s*$', body[put.end():], re.M)
        if not ex:
            continue
        hits.append((s, e, put.group(1), put.end() + ex.start()))
    if len(hits) != 1:
        raise SourceError(f'小米相机：找到 {len(hits)} 处角色表构建位置（应为 1）：这个版本没核对过，不打补丁')
    s, e, field, at = hits[0]
    body = text[s:e]
    loc = re.search(r'^(\s*)\.locals (\d+)\s*$', body, re.M)
    nloc = int(loc.group(2))
    params = _param_registers(body.split('\n', 1)[0])
    # two fresh registers above every existing local; 4-bit operands (35c invoke, 22c iget) need them below 16,
    # and the parameter registers move up by two with them
    if nloc + 2 + params > 16:
        raise SourceError(f'小米相机：角色表方法的寄存器太多（locals {nloc} + 参数 {params}），这个版本没核对过')
    a, b = f'v{nloc}', f'v{nloc + 1}'
    ind = loc.group(1)
    code = [f'{ind}{MARK}: roles the Lenovo HAL does not publish', f'{ind}iget-object {a}, p0, {cls}->{field}:Landroid/util/SparseIntArray;']
    for role in ROLES:
        done = f':tb710fu_role{role}'
        code += [f'{ind}const/4 {b}, {role:#x}',
                 f'{ind}invoke-virtual {{{a}, {b}}}, Landroid/util/SparseIntArray;->indexOfKey(I)I',
                 f'{ind}move-result {b}',
                 f'{ind}if-gez {b}, {done}',
                 f'{ind}const/4 {b}, {role:#x}',
                 f'{ind}invoke-virtual {{{a}, {b}, {b}}}, Landroid/util/SparseIntArray;->put(II)V',
                 f'{ind}{done}']
    code += [f'{ind}# tb710fu (#169): the rear macro camera', f'{ind}' + MACRO_HELPER_CALL % a]
    body = body[:at] + '\n'.join(code) + '\n' + body[at:]
    body = body[:loc.start()] + f'{ind}.locals {nloc + 2}' + body[loc.end():]
    return text[:s] + body + text[e:]


def _param_registers(decl):
    """Registers taken by the parameters of a .method line (p0 included for non-static methods)."""
    sig = re.search(r'\((.*?)\)', decl).group(1)
    n = 0 if ' static ' in f' {decl} ' else 1
    for t in re.findall(r'\[*(?:L[^;]+;|[ZBSCIJFD])', sig):
        n += 2 if t in ('J', 'D') else 1
    return n


def patch_lut_check(text):
    """Replace the MIVILutSaver.testPermission() call and its move-result with "true"; None when absent.

    >>> src = '''    invoke-static {}, Lcom/xiaomi/camera/mivi/filter/MIVILutSaver;->testPermission()Z
    ...
    ...     move-result p0
    ...
    ...     if-nez p0, :cond_1'''
    >>> out = patch_lut_check(src)
    >>> 'testPermission' in out, 'const/16 p0, 0x1' in out
    (False, True)
    """
    if LUT_CALL not in text:
        return None
    pat = re.compile(r'^(\s*)invoke-static \{\}, %s\s*\n(?:\s*\n)*\s*move-result ([vp]\d+)\s*$' % re.escape(LUT_CALL), re.M)
    hits = pat.findall(text)
    if len(hits) != 1 or text.count(LUT_CALL) != 1:
        raise SourceError(f'小米相机：MIVILutSaver.testPermission() 调用有 {text.count(LUT_CALL)} 处（应为 1）：不打补丁')
    ind, reg = hits[0]
    # const/16 has an 8-bit register field, so any v / p register of the method fits
    return pat.sub(f'{ind}{MARK}: the persist write test cannot pass on the Lenovo persist\n{ind}const/16 {reg}, 0x1', text)


# The accessors and register allocation below belong to this exact primary dex.
# Other versions continue through the existing front-camera build.
STILL_DEX_SHA256 = '61710a399364f7809710e529d2cd88bd052db8b0587229b000587eb8bd7fc3d5'


def _lenovo_branch(device, expected, label):
    return (
        f'    const-string {device}, "ro.product.vendor.device"\n'
        f'    invoke-static {{{device}}}, Llr/g;->a(Ljava/lang/String;)Ljava/lang/String;\n'
        f'    move-result-object {device}\n'
        f'    const-string {expected}, "TB710FU"\n'
        f'    invoke-virtual {{{expected}, {device}}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n'
        f'    move-result {device}\n'
        f'    if-nez {device}, {label}\n\n'
    )


def patch_still_paths(decoded):
    """Use JPEG stills and single-camera portrait on this Lenovo vendor build."""
    targets = (
        ('smali/He/c.smali', '"persist.vendor.camera.mivi.version"',
         '    iget-object v0, p0, LHe/c;->e:', '    :cond_0\n    const/4 v1, 0x0',
         _lenovo_branch('v0', 'v1', ':cond_0')),
        ('smali/com/android/camera/data/data/i.smali', '"pref_camera_parallel_process_enable_key"',
         '    sget-boolean v0, LHe/c;->i:Z', '    :cond_0\n    const/4 v0, 0x0',
         _lenovo_branch('v0', 'v1', ':cond_0')),
        # Portrait mode 0xab sets a device-specific dual/depth flag. Use its existing false branch:
        # the Lenovo camera advertises JPEG and preview, but no Y16 depth output for either lens.
        ('smali/com/android/camera/module/Camera2Module.smali',
         '.method private updateShotDetermine(Landroid/hardware/camera2/CaptureResult;Lh9/H1$a;)V',
         '    iget-object v3, v0, Lcom/android/camera/module/F;->mCameraManager:Lh6/n;\n\n'
         '    invoke-interface {v3}, Lh6/n;->a0()Z', '    :cond_1\n    move v12, v13',
         _lenovo_branch('v3', 'v4', ':cond_1')),
    )
    for rel, method_anchor, insertion, disabled, guard in targets:
        path = os.path.join(decoded, rel)
        with open(path, encoding='utf-8') as f:
            text = f.read()
        methods = [text[s:e] for s, e in _methods(text) if method_anchor in text[s:e]]
        if len(methods) != 1 or methods[0].count(insertion) != 1 or disabled not in methods[0]:
            raise SourceError(f'小米相机：{rel} 的拍照能力判断与已验证版本不符')
        body = methods[0]
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text.replace(body, body.replace(insertion, guard + insertion)))


def patch_beauty_crash(decoded):
    """Stop the beauty panel crashing on this Lenovo vendor build (#213).

    Xiaomi Camera reads its beauty version from the vendor tag
    com.xiaomi.camera.supportedfeatures.beautyVersion. Lenovo CamX does not publish it, so j.m() falls back to 2
    (legacy) and m0.O() adds the old beauty item type "1", which this app version's FragmentBeauty
    (fragment/P.initView) no longer handles: RuntimeException "unknown beauty type". On Xiaomi hardware with the
    tag the modern item type "2" is added instead and the same panel handles it. Four edits, for the verified dex:

      1. j.n(): a missing beauty-version tag reports version 3 (the oldest modern one) instead of -1. j.m() then
         returns 3, W1() is true and the app takes its modern beauty path (item type "2", sliders feed updateBeauty).
      2. m0.r(): the legacy item factory returns type "2", so the existing modern beauty tab (x4.r) is used even
         if a remaining legacy branch ever adds that item.
      3. P.initView(): unsupported beauty types are skipped (continue the item loop) instead of throwing, so any
         other stale item the Lenovo camera capabilities may produce cannot crash the camera either.
      4. P.initView(): when the item loop ends with no page at all, the modern beauty page (x4.r, the one item
         type "2" gets) is added. On the front camera the capture mode adds only item type "4" (3D beauty), whose
         page needs the beauty JSON that Xiaomi's HAL publishes in a vendor tag ("JSON is NULL unsupported! scene
         is 4"); Lenovo CamX publishes none, edit 3 skips it and the pager was empty, so er(), getHeight() and the
         other callers that read the current page threw IndexOutOfBoundsException (#213, 01-02). The page is added
         only when no page was produced, so a mode that already has pages gets no duplicate. The anchor is the
         loop-exit label and the line after it (v10, the loop's scratch register, is dead there). Limit: er() and
         ig() use the item's position as the page index, so a mode with several items that are all skipped would
         still read past the single page; only one-item lists (the front camera's) are covered. Like the rear
         camera's page, its sliders set xiaomi.beauty.* keys the Lenovo HAL does not know.
    Returns the patched smali paths reloaded into the APK (they live in classes.dex and classes3.dex).
    """
    targets = (
        ('smali/h9/j.smali', '.method public final n()I',
         '    const/4 v0, -0x1', '    const/4 v0, 0x3', 'Lda/D0;->V:Lda/K0;'),
        ('smali/v2/m0.smali', '.method public static r()Lcom/android/camera/data/data/d;',
         '    const-string v1, "1"', '    const-string v1, "2"', 'key = "!isSmoothDependBeautyVersion"'),
        ('smali_classes3/com/android/camera/fragment/P.smali',
         '.method public final initView(Landroid/view/View;)V',
         '    if-eqz v12, :cond_13', '    if-eqz v12, :goto_2', ':goto_2'),
        ('smali_classes3/com/android/camera/fragment/P.smali',
         '.method public final initView(Landroid/view/View;)V',
         '    :cond_14\n    new-instance v2, LS9/F5;',
         '    :cond_14\n'
         '    invoke-virtual {v8}, Ljava/util/ArrayList;->isEmpty()Z\n'
         '    move-result v10\n'
         '    if-eqz v10, :tb710fu_beauty_pages\n'
         '    new-instance v10, Lx4/r;\n'
         '    invoke-direct {v10}, Lx4/r;-><init>()V\n'
         '    invoke-virtual {v8, v10}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n'
         '    :tb710fu_beauty_pages\n'
         '    new-instance v2, LS9/F5;',
         'invoke-direct {v1, v2, v8, v9}, Lcom/android/camera/fragment/j;-><init>('),
    )
    changed = []
    for rel, method_anchor, old, new, guard in targets:
        path = os.path.join(decoded, rel)
        with open(path, encoding='utf-8') as f:
            text = f.read()
        methods = [text[s:e] for s, e in _methods(text) if method_anchor in text[s:e]]
        # whole lines only: ':goto_2' must not match ':goto_20', ':cond_13' not ':cond_130'
        line = re.compile(r'(?m)^' + re.escape(old) + r'$')
        has_guard = (re.search(r'(?m)^\s*' + re.escape(guard) + r'\s*$', methods[0]) if guard.startswith(':')
                     else guard in methods[0]) if len(methods) == 1 else False
        if len(methods) != 1 or len(line.findall(methods[0])) != 1 or not has_guard:
            raise SourceError(f'小米相机：{rel} 的美颜类型逻辑与已验证版本不符')
        body = methods[0]
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text.replace(body, line.sub(lambda m: new, body)))
        changed.append(rel)
    return changed


def patch_tree(decoded):
    """Patch an apktool-decoded tree in place; returns the two patched smali paths (relative)."""
    found = {'role': [], 'lut': []}
    for path in sorted(glob.glob(os.path.join(decoded, 'smali*', '**', '*.smali'), recursive=True)):
        text = open(path, encoding='utf-8').read()
        for key, fn in (('role', patch_role_table), ('lut', patch_lut_check)):
            out = fn(text)
            if out is None:
                continue
            found[key].append(os.path.relpath(path, decoded))
            if out != text:
                open(path, 'w', encoding='utf-8').write(out)
                text = out
    for key, what in (('role', '角色表'), ('lut', 'MIVILutSaver.testPermission()')):
        if len(found[key]) != 1:
            raise SourceError(f'小米相机：{what} 应在 1 个文件里，找到 {len(found[key])} 个：这个版本没核对过，不打补丁')
    # the helper the role table now calls goes into the same dex (only that dex changes)
    root = found['role'][0].split(os.sep, 1)[0]
    helper = os.path.join(decoded, root, *MACRO_HELPER[1:-1].split('/')) + '.smali'
    if glob.glob(os.path.join(decoded, 'smali*', *MACRO_HELPER[1:-1].split('/')) + '.smali'):
        raise SourceError(f'小米相机里已经有 {MACRO_HELPER}：不打补丁')
    os.makedirs(os.path.dirname(helper), exist_ok=True)
    with open(helper, 'w', encoding='utf-8') as f:
        f.write(MACRO_HELPER_SMALI)
    return found['role'][0], found['lut'][0]


def _deobfuscated(name):
    """The device feature classes are named com.mi.device.* with every character XORed with one key."""
    k = ord(name[0]) ^ ord('c')
    return ''.join(chr(ord(c) ^ k) for c in name)


# The feature class Xiaomi Camera loads for this ROM (ro.product.device = yupei), its base class, and the base
# class's y3() body ("isSupportProSAT": true only for the Redmi K series), as decoded from 6.6.000820.0.
MACRO_DEVICE = 'com/mi/device/Yupei'
MACRO_BASE = 'com/mi/device/common/Common'
MACRO_BASE_Y3 = 'com/mi/device/redmi/CommonKseries'


def patch_macro_feature(decoded):
    """Give the yupei feature class y3() = true; returns the patched smali path (relative). Verified version only."""
    classes = {}
    for path in glob.glob(os.path.join(decoded, 'smali*', '*.smali')):
        name = os.path.basename(path)[:-len('.smali')]
        if name and ord(name[0]) > 0x7f:
            plain = _deobfuscated(name).replace('.', '/')
            if plain in (MACRO_DEVICE, MACRO_BASE, MACRO_BASE_Y3):
                if plain in classes:
                    raise SourceError(f'小米相机：{plain} 有两个类：这个版本没核对过')
                classes[plain] = (name, path)
    if len(classes) != 3:
        raise SourceError(f'小米相机：微距要用的设备特性类不全（找到 {sorted(classes)}）：这个版本没核对过')
    base_text = open(classes[MACRO_BASE][1], encoding='utf-8').read()
    want = f'.method public y3()Z\n    .locals 0\n\n    instance-of p0, p0, L{classes[MACRO_BASE_Y3][0]};\n\n    return p0\n.end method'
    if base_text.count(want) != 1:
        raise SourceError('小米相机：设备特性基类的 y3() 与已验证版本不符：不打补丁')
    name, path = classes[MACRO_DEVICE]
    text = open(path, encoding='utf-8').read()
    _require_ancestor(decoded, name, classes[MACRO_BASE][0])
    if re.search(r'^\.method .* y3\(\)Z', text, re.M):
        raise SourceError('小米相机：yupei 设备特性类已经有 y3()：这个版本没核对过，不打补丁')
    text = text.rstrip('\n') + ('\n\n# tb710fu (#169): show the macro switch (the rear macro camera, see MiuiCameraRoles)\n'
                                '.method public final y3()Z\n    .locals 1\n\n    const/4 v0, 0x1\n\n    return v0\n.end method\n')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return os.path.relpath(path, decoded)


def _require_ancestor(decoded, name, base):
    """Raise unless `base` is a superclass of `name` (both top-level classes of the decoded tree)."""
    def sup(n):
        hits = glob.glob(os.path.join(decoded, 'smali*', *n.split('/')) + '.smali')
        if len(hits) != 1:
            return None
        m = re.search(r'^\.super L([^;]+);', open(hits[0], encoding='utf-8').read(), re.M)
        return m and m.group(1)
    n = sup(name)
    for _ in range(8):
        if n is None:
            break
        if n == base:
            return
        n = sup(n)
    raise SourceError('小米相机：yupei 设备特性类不是从 Common 派生的：这个版本没核对过')


# ---------------------------------------------------------------- build

_JAVA = []


def find(name):
    """Path of java / apktool / zipalign / apksigner / aapt2, or None (macOS's /usr/bin/java stub does not count)."""
    if name == 'java':
        if _JAVA:
            return _JAVA[0]
        home = os.environ.get('JAVA_HOME')
        cands = ([os.path.join(home, 'bin', 'java')] if home else []) + [shutil.which('java')] + \
            ['/opt/homebrew/opt/openjdk/bin/java', '/usr/local/opt/openjdk/bin/java']
        found = next((c for c in cands if c and os.access(c, os.X_OK) and _java_ok(c)), None)
        if found:
            _JAVA.append(found)
        return found
    return shutil.which(name) or _kit_tool(name) or _sdk_tool(name)


def _kit_tool(name):
    rt = os.environ.get('TBKIT_RT')
    if not rt:
        return None
    if sys.platform == 'cygwin' and len(rt) >= 3 and rt[0].isalpha() and rt[1:3] in (':\\', ':/'):
        rt = '/cygdrive/' + rt[0].lower() + rt[2:].replace('\\', '/')
    for exe in (name, name + '.exe'):
        p = os.path.join(rt, 'build-tools', exe)
        if os.path.isfile(p) and (os.name == 'nt' or sys.platform == 'cygwin' or os.access(p, os.X_OK)):
            return p
    return None


def tool_env():
    """Environment with the found Java and build-tools (aapt2 for apktool) first on PATH."""
    env = dict(os.environ)
    extra = []
    java = find('java')
    if java:
        extra.append(os.path.dirname(java))
        env.setdefault('JAVA_HOME', os.path.dirname(os.path.dirname(os.path.realpath(java))))
    aapt2 = find('aapt2')
    if aapt2:
        extra.append(os.path.dirname(aapt2))
    if extra:
        env['PATH'] = os.pathsep.join(dict.fromkeys(extra)) + os.pathsep + env.get('PATH', '')
    return env


def tools():
    """Paths of java, apktool, zipalign, apksigner; SourceError naming what is missing."""
    found, missing = {}, []
    for n in ('java', 'apktool', 'zipalign', 'apksigner'):
        p = find(n)
        if p:
            found[n] = p
        else:
            missing.append(n)
    if missing:
        raise SourceError('小米相机前摄修复和亮度映射 overlay 要 ' + '、'.join(missing) +
                          '：JDK + apktool；zipalign / apksigner 在 Android SDK build-tools 里（见 docs/testing.md）')
    ver = apktool_version(found['apktool'])
    if ver and ver < APKTOOL_MIN:
        raise SourceError(apktool_too_old(found['apktool'], ver) + ' → ' + APKTOOL_HINT)
    return found


# Older apktool cannot decode the resource tables of Android 16 / 17 APKs (Ubuntu 26.04's 2.7.0 stops in
# ARSCDecoder on Lenovo's LgsiFrameworksOverlay.apk, #155); 2.10.0 and 3.0.3 are known to work.
APKTOOL_MIN = (2, 10, 0)


def apktool_version(path):
    """apktool's version as a tuple, or None when it cannot be read (then nothing is enforced)."""
    try:
        p = subprocess.run([path, '--version'], capture_output=True, text=True, encoding='utf-8', errors='replace',
                           timeout=60, env=tool_env())
    except (OSError, subprocess.SubprocessError):
        return None
    for line in p.stdout.splitlines():
        m = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)(?:[-.+ ].*)?', line.strip())
        if m:
            return tuple(int(x) for x in m.groups())
    return None


def apktool_too_old(path, ver):
    return (f'apktool {".".join(map(str, ver))}（{path}）太旧：解不了 Android 16 / 17 的资源表，'
            f'要 {".".join(map(str, APKTOOL_MIN))} 以上（Debian / Ubuntu 自带的往往更旧）')


APKTOOL_HINT = '从 https://apktool.org/ 下载官方 apktool 包装脚本和 jar，放到 PATH 里排在系统 apktool 前面'


def _sdk_tool(name):
    roots = [os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT'),
             os.path.expanduser('~/Library/Android/sdk'), os.path.expanduser('~/Android/Sdk'),
             '/opt/homebrew/share/android-commandlinetools', '/usr/local/share/android-commandlinetools']
    for r in filter(None, roots):
        # newest build-tools by version number (a text sort puts 9.0.0 after 36.0.0)
        exes = [name, name + '.exe'] if os.name == 'nt' or sys.platform == 'cygwin' else [name]
        cands = []
        for exe in exes:
            cands.extend(glob.glob(os.path.join(r, 'build-tools', '*', exe)))
        cands.sort(key=lambda c: tuple(int(x) for x in re.findall(r'\d+', os.path.basename(os.path.dirname(c)))))
        if cands:
            return cands[-1]
    return None


def _java_ok(p):
    try:
        return subprocess.run([p, '-version'], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def run(cmd, what):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=tool_env())
    if p.returncode:
        raise SourceError(f'{what} 失败：{(p.stdout + p.stderr).strip()[-600:]}')
    return p.stdout


SIGNATURE_FILES = re.compile(r'^META-INF/([^/]+\.(SF|RSA|DSA|EC)|MANIFEST\.MF)$', re.I)


def _dex_of(smali_rel):
    """smali/... -> classes.dex, smali_classes7/... -> classes7.dex"""
    top = smali_rel.replace('\\', '/').split('/', 1)[0]
    return 'classes.dex' if top == 'smali' else top.replace('smali_', '') + '.dex'


def build(apk, out_apk, work):
    """Patched, aligned and signed copy of apk at out_apk; returns what changed (for framework.json).

    Only the dex files go through apktool: an APK holds entries whose names differ only in case (Xiaomi's
    obfuscated res/-KN.xml and res/-kn.xml), which a case-insensitive file system (macOS) merges when the whole
    APK is unpacked to disk. So the result is the original APK, entry by entry (same order and name, the original
    compressed bytes copied as they are, see repack()), with only the patched dex replaced (stored) and the old
    signature files dropped; then zipalign and apksigner. Byte-reproducible given the same apktool / smali.
    The work directory is removed afterwards, also on failure.
    """
    t = tools()
    for n in ('testkey.pk8', 'testkey.x509.pem'):
        if not os.path.isfile(os.path.join(KEY_DIR, n)):
            raise SourceError(f'缺 tools/apksign/{n}（仓库自带，重新检出）')
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    try:
        return _build(t, apk, out_apk, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _build(t, apk, out_apk, work):
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        if len(set(names)) != len(names):
            raise SourceError('小米相机 APK 里有重名的条目：不打补丁')
        dexes = [n for n in names if re.fullmatch(r'classes\d*\.dex', n)]
        primary_dex_sha256 = hashlib.sha256(z.read('classes.dex')).hexdigest()
        lenovo_stills = primary_dex_sha256 == STILL_DEX_SHA256
        if not lenovo_stills:
            print(f'  ⚠ 小米相机主 dex 与已验证的 6.6.000820.0 不匹配（SHA-256 {primary_dex_sha256}），'
                  '跳过全尺寸拍照、单摄人像修复（#88）和微距入口（#169）', flush=True)
        # a dex-only copy for apktool (the manifest so apktool accepts it, no resources)
        dex_apk = os.path.join(work, 'dex-only.apk')
        with zipfile.ZipFile(dex_apk, 'w', zipfile.ZIP_DEFLATED) as d:
            for n in ['AndroidManifest.xml'] + dexes:
                d.writestr(n, z.read(n))
    dec = os.path.join(work, 'decoded')
    run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_apk], 'apktool 解包小米相机的 dex')
    role, lut = patch_tree(dec)
    macro = None
    beauty = []
    if lenovo_stills:
        patch_still_paths(dec)
        beauty = patch_beauty_crash(dec)
        macro = patch_macro_feature(dec)
    rebuilt = os.path.join(work, 'rebuilt.apk')
    run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包小米相机的 dex')
    patched = {_dex_of(role), _dex_of(lut)}
    if lenovo_stills:
        patched.update({'classes.dex', _dex_of(macro)})
        patched.update(_dex_of(p) for p in beauty)
    with zipfile.ZipFile(rebuilt) as r:
        new_dex = {n: r.read(n) for n in patched}
    unsigned = os.path.join(work, 'unsigned.apk')
    repack(apk, unsigned, new_dex)
    with zipfile.ZipFile(apk) as z, zipfile.ZipFile(unsigned) as u:
        want = [n for n in z.namelist() if not SIGNATURE_FILES.match(n)]
        if u.namelist() != want or u.testzip() is not None:
            raise SourceError('小米相机：重新打包后的条目和原 APK 对不上（或校验和不对）：不打补丁')
    aligned = os.path.join(work, 'aligned.apk')
    run([t['zipalign'], '-f', '-p', '4', unsigned, aligned], 'zipalign')
    signed = os.path.join(work, 'signed.apk')
    # apksigner picks the schemes for the APK's minSdk (v3 for this one, like the original); no v4 .idsig side file
    # (only incremental install uses it), so only the APK leaves work/
    run([t['apksigner'], 'sign', '--v4-signing-enabled', 'false', '--key', os.path.join(KEY_DIR, 'testkey.pk8'),
         '--cert', os.path.join(KEY_DIR, 'testkey.x509.pem'), '--out', signed, aligned], 'apksigner 签名')
    run([t['apksigner'], 'verify', signed], 'apksigner 核对签名')
    with zipfile.ZipFile(apk) as z, zipfile.ZipFile(signed) as g:
        orig = {n for n in z.namelist() if not SIGNATURE_FILES.match(n)}
        got = {n for n in g.namelist() if not SIGNATURE_FILES.match(n)}
        if orig != got:
            raise SourceError(f'小米相机：签名后的条目和原 APK 不一致（少 {len(orig - got)}、多 {len(got - orig)}）：不打补丁')
        changed = sorted(n for n in orig if z.getinfo(n).CRC != g.getinfo(n).CRC)
        if set(changed) != patched:
            raise SourceError(f'小米相机：内容变了的条目是 {changed}，应只有 {sorted(patched)}：不打补丁')
    shutil.copyfile(signed, out_apk)
    return {'role_table': role, 'lut_check': lut, 'lenovo_stills': lenovo_stills, 'beauty_crash': beauty,
            'macro_feature': macro, 'primary_dex_sha256': primary_dex_sha256, 'dex': sorted(patched),
            'tools': versions(t)}


def repack(src_apk, dst, replace, drop=SIGNATURE_FILES, label='小米相机'):
    """dst = src_apk without the entries matching `drop` (its signature files); every other entry keeps its compressed bytes exactly as they are
    (no recompression, so the result does not depend on this host's zlib), the entries in `replace` are stored
    uncompressed (Android reads uncompressed dex directly). Same order, names, method and timestamps; no extra fields
    or data descriptors (zipalign pads, apksigner signs)."""
    import struct
    with zipfile.ZipFile(src_apk) as z, open(src_apk, 'rb') as f, open(dst, 'wb') as o:
        central = []
        for info in z.infolist():
            if drop is not None and drop.match(info.filename):
                continue
            name = info.filename.encode('utf-8')
            flags = 0x800 if any(ord(c) > 127 for c in info.filename) else 0
            if info.filename in replace:
                data = replace[info.filename]
                method, crc, csize, usize = zipfile.ZIP_STORED, zlib.crc32(data) & 0xffffffff, len(data), len(data)
            else:
                f.seek(info.header_offset)
                sig, *_rest, nlen, elen = struct.unpack('<IHHHHHIIIHH', f.read(30))
                if sig != 0x04034b50 or info.flag_bits & 1:
                    raise SourceError(f'{label}：{info.filename} 的本地头不对或是加密的：不打补丁')
                f.seek(info.header_offset + 30 + nlen + elen)
                data = f.read(info.compress_size)
                method, crc, csize, usize = info.compress_type, info.CRC, info.compress_size, info.file_size
            if max(csize, usize, o.tell()) >= 0xffffffff:
                raise SourceError(f'{label}：需要 zip64，不打补丁')
            y, mo, d, h, mi, sec = info.date_time
            dtime, ddate = (h << 11) | (mi << 5) | (sec // 2), ((y - 1980) << 9) | (mo << 5) | d
            off = o.tell()
            o.write(struct.pack('<IHHHHHIIIHH', 0x04034b50, 20, flags, method, dtime, ddate, crc, csize, usize,
                                len(name), 0) + name)
            o.write(data)
            central.append(struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, 20, 20, flags, method, dtime, ddate, crc,
                                       csize, usize, len(name), 0, 0, 0, 0, 0, off) + name)
        cd_off = o.tell()
        for c in central:
            o.write(c)
        if len(central) >= 0xffff or cd_off >= 0xffffffff:
            raise SourceError(f'{label}：需要 zip64，不打补丁')
        o.write(struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, len(central), len(central), o.tell() - cd_off, cd_off, 0))


def versions(t):
    """Tool versions for framework.json (the rebuilt dex depends on apktool / smali)."""
    out = {}
    for n, args in (('apktool', ['--version']), ('apksigner', ['version']), ('java', ['-version'])):
        try:
            p = subprocess.run([t[n]] + args, capture_output=True, text=True, encoding='utf-8', errors='replace',
                               timeout=60, env=tool_env())
            # the version line, not JVM warnings (java prints its version on stderr, the others on stdout)
            lines = [l for l in (p.stderr if n == 'java' else p.stdout).splitlines() if re.search(r'\d+\.\d+|version', l)]
            out[n] = lines[0].strip()[:80] if lines else '?'
        except (OSError, subprocess.SubprocessError):
            out[n] = '?'
    return out
