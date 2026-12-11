"""Patch services.jar so the pen works when the user picks 90 or 144 Hz (#160).

The Lenovo panel (NT36532 touch and display in one chip) cannot sense the active pen at every refresh rate: here
60 and 120 Hz work, 90 and 144 Hz do not (no pen input event at all). Lenovo's own feature list says so
(ZuiSpecialPenRefreshRate: "Some refreshrate cannot support pen event due to hardware limitation of screen, we
change refresh rate to another value to support pen event", e.g. 144 -> 120), and the stock system does it in its
InputFlinger + SurfaceFlinger (invokeSfBoost 119/120 -> notifyPenEvent -> a pen-safe rate for
ro.surface_flinger.set_pen_timer_ms). Both are Xiaomi's here, which do not know about it.

Same idea in the Xiaomi system_server: InputManagerService.notifyStylusGestureStarted (called by the input reader
when a stylus gesture starts) also calls TbPenRefreshRate.onStylus, which caps the refresh rate through the Xiaomi
DisplayModeDirectorStub.setLockedMaxRefreshRate (its MIUI vote, the same path Xiaomi uses to cap video): 120 Hz,
or 60 Hz when the user picked a rate between them (90). 5 s after the last pen gesture the cap is removed. The
work runs on BackgroundThread; the input thread only re-arms a Handler callback.

Like the other dex patches only the dex with InputManagerService goes through apktool (the new class is added to
the same dex); the jar is the original one entry by entry with only that dex replaced, then zipalign. When an
anchor is missing (another Xiaomi version) nothing is patched and framework.json says why.
"""
import hashlib, os, re, shutil, zipfile

from . import miuicamera
from .sources import SourceError

MARK = 'TbPenRefreshRate'
IMS = 'com/android/server/input/InputManagerService.smali'
STUB = 'com/android/server/display/mode/DisplayModeDirectorStub.smali'
NEW = 'com/android/server/display/mode/TbPenRefreshRate.smali'
HELPER_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smali', 'TbPenRefreshRate.smali')
METHOD = '.method private notifyStylusGestureStarted(IJ)V'
CALL = ('    invoke-virtual {v0, p1, p2, p3}, Lcom/android/server/input/BatteryController;'
        '->notifyStylusGestureStarted(IJ)V\n')
HOOK = ('\n    iget-object v0, p0, Lcom/android/server/input/InputManagerService;->mContext:Landroid/content/Context;\n\n'
        '    invoke-static {v0}, Lcom/android/server/display/mode/TbPenRefreshRate;->onStylus(Landroid/content/Context;)V\n')


class Skip(Exception):
    """The anchors are not there: leave the jar as it is."""


def patch_ims(smali):
    if MARK in smali:
        raise Skip('已经有补丁标记')
    if smali.count(METHOD) != 1:
        raise Skip(f'{METHOD} 有 {smali.count(METHOD)} 处（应为 1）')
    body = smali[smali.index(METHOD):]
    body = body[:body.index('.end method')]
    if body.count(CALL) != 1:
        raise Skip('notifyStylusGestureStarted 里找不到 BatteryController 的调用')
    if '.field private final mContext:Landroid/content/Context;' not in smali:
        raise Skip('InputManagerService 没有 mContext 字段')
    return smali.replace(body, body.replace(CALL, CALL + HOOK, 1), 1)


def check_stub(smali):
    for need in ('.class public interface abstract Lcom/android/server/display/mode/DisplayModeDirectorStub;',
                 '.method public static getInstance()Lcom/android/server/display/mode/DisplayModeDirectorStub;',
                 '.method public setLockedMaxRefreshRate(F)V'):
        if need not in smali:
            raise Skip(f'DisplayModeDirectorStub 里没有 {need.split()[-1]}')


def build(jar, out_jar, work):
    """Patched copy of jar at out_jar; returns what happened (for framework.json). out_jar is only written when
    patched. The work directory is removed afterwards, also on failure."""
    res = {'patched': False, 'source_sha256': hashlib.sha256(open(jar, 'rb').read()).hexdigest()}
    t = miuicamera.tools()
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    try:
        with zipfile.ZipFile(jar) as z:
            names = z.namelist()
            if len(set(names)) != len(names):
                raise SourceError('services.jar 里有重名的条目：不打补丁')
            dexes = [n for n in names if re.fullmatch(r'classes\d*\.dex', n)]
            hit = [n for n in dexes if b'Lcom/android/server/input/InputManagerService;' in z.read(n)
                   and b'notifyStylusGestureStarted' in z.read(n)]
            if len(hit) != 1:
                res['reason'] = f'含 InputManagerService.notifyStylusGestureStarted 的 dex 有 {len(hit)} 个（应为 1）'
                return res
            dex = hit[0]
            dex_jar = os.path.join(work, 'dex-only.jar')
            with zipfile.ZipFile(dex_jar, 'w', zipfile.ZIP_STORED) as d:
                d.writestr('classes.dex', z.read(dex))     # one dex: apktool decodes it into smali/
            stub_in = [n for n in dexes if b'Lcom/android/server/display/mode/DisplayModeDirectorStub;' in z.read(n)
                       and b'setLockedMaxRefreshRate' in z.read(n)]
        dec = os.path.join(work, 'decoded')
        miuicamera.run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_jar], 'apktool 解包 services 的 dex')
        root = os.path.join(dec, 'smali')
        try:
            if not stub_in:
                raise Skip('没有带 setLockedMaxRefreshRate 的 DisplayModeDirectorStub')
            if os.path.isfile(os.path.join(root, STUB)):
                check_stub(open(os.path.join(root, STUB), encoding='utf-8').read())
            if os.path.exists(os.path.join(root, NEW)):
                raise Skip(f'{NEW} 已经存在')
            ims = os.path.join(root, IMS)
            if not os.path.isfile(ims):
                raise Skip(f'{dex} 里没有 {IMS}')
            text = patch_ims(open(ims, encoding='utf-8').read())
        except Skip as e:
            res['reason'] = str(e)
            return res
        open(ims, 'w', encoding='utf-8').write(text)
        shutil.copyfile(HELPER_SRC, os.path.join(root, NEW))
        rebuilt = os.path.join(work, 'rebuilt.jar')
        miuicamera.run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包 services 的 dex')
        with zipfile.ZipFile(rebuilt) as r:
            new = r.read('classes.dex')
        if b'Lcom/android/server/display/mode/TbPenRefreshRate;' not in new or b'onStylus' not in new:
            raise SourceError('services：重新打包后的 dex 里没有 TbPenRefreshRate')
        unaligned = os.path.join(work, 'unaligned.jar')
        miuicamera.repack(jar, unaligned, {dex: new}, drop=None, label='services')
        aligned = os.path.join(work, 'aligned.jar')
        miuicamera.run([t['zipalign'], '-f', '-p', '4', unaligned, aligned], 'zipalign')
        with zipfile.ZipFile(jar) as z, zipfile.ZipFile(aligned) as g:
            if g.namelist() != z.namelist() or g.testzip() is not None:
                raise SourceError('services：重新打包后的条目和原 jar 对不上（或校验和不对）')
            changed = [n for n in names if z.getinfo(n).CRC != g.getinfo(n).CRC]
            if changed != [dex]:
                raise SourceError(f'services：内容变了的条目是 {changed}，应只有 {dex}')
        shutil.copyfile(aligned, out_jar)
        res.update(patched=True, dex=dex, output_sha256=hashlib.sha256(open(out_jar, 'rb').read()).hexdigest(),
                   tools=miuicamera.versions(t))
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)
