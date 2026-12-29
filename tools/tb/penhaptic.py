"""Patch services.jar so the Lenovo Tab Pen Pro / Pro 2 vibrates while writing, as on the stock system (#247).

The Pro pens have their own motor. The Lenovo stock system_server (ZuiPenHapticPolicy / ZuiPenHapticService in the
1.5.04.495 services.jar) drives it over Bluetooth LE GATT: when a Pro pen connects it switches haptics on (touch HAL
setHaptics(1), the pen's switch characteristic), and while the pen hovers over the screen it tells the pen which
friction waveform to play; the pen then plays it by itself as it writes. The Xiaomi system has none of this, so the
pen stays silent. Protocol and defaults: tools/tb/java/TbPenHaptic.java.

The new class com.android.server.input.TbPenHaptic (tools/tb/smali/penhaptic/, generated from the Java source by
tools/tb/java/build.sh) does the same from InputManagerService: interceptKeyBeforeQueueing (the touch chip's KEY 249,
sent while the pen is near) and notifyStylusGestureStarted arm the waveform, 10 s without them stops it. The hooks sit
at the same anchors as penrate.py (independent of whether that patch applied). Pens other than the Pro (by
Bluetooth name) are left alone.

Not tested with a real Pro pen (the reference tablet has a Tab Pen Plus, which has no motor): first version for
testers. Like the other dex patches only the dex with InputManagerService goes through apktool; when an anchor is
missing nothing is patched and framework.json says why.
"""
import glob, hashlib, os, re, shutil, zipfile

from . import miuicamera
from .sources import SourceError

PKG = 'com/android/server/input'
IMS = f'{PKG}/InputManagerService.smali'
HELPER_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smali', 'penhaptic')
CLS = 'Lcom/android/server/input/TbPenHaptic;'
CTX = '    iget-object v0, p0, Lcom/android/server/input/InputManagerService;->mContext:Landroid/content/Context;\n\n'
METHOD = '.method private notifyStylusGestureStarted(IJ)V'
CALL = ('    invoke-virtual {v0, p1, p2, p3}, Lcom/android/server/input/BatteryController;'
        '->notifyStylusGestureStarted(IJ)V\n')
HOOK = '\n' + CTX + f'    invoke-static {{v0}}, {CLS}->onPen(Landroid/content/Context;)V\n'
KEY_METHOD = '.method public interceptKeyBeforeQueueing(Landroid/view/KeyEvent;I)I'
# v0 is free here: the next instruction loads the window manager callbacks into it (penrate.py uses it the same way)
KEY_ANCHOR = ('    iget-object v0, p0, Lcom/android/server/input/InputManagerService;->mWindowManagerCallbacks:'
              'Lcom/android/server/input/InputManagerService$WindowManagerCallbacks;\n')
KEY_HOOK = CTX + f'    invoke-static {{v0, p1}}, {CLS}->onKey(Landroid/content/Context;Landroid/view/KeyEvent;)V\n\n'


class Skip(Exception):
    """The anchors are not there: leave the jar as it is."""


def method_body(smali, head):
    if smali.count(head) != 1:
        raise Skip(f'{head} 有 {smali.count(head)} 处（应为 1）')
    body = smali[smali.index(head):]
    return body[:body.index('.end method')]


def patch_ims(smali):
    if 'TbPenHaptic' in smali:
        raise Skip('InputManagerService 已经打过补丁')
    if '.field private final mContext:Landroid/content/Context;' not in smali:
        raise Skip('InputManagerService 没有 mContext 字段')
    body = method_body(smali, METHOD)
    if body.count(CALL) != 1:
        raise Skip('notifyStylusGestureStarted 里找不到 BatteryController 的调用')
    key = method_body(smali, KEY_METHOD)
    if key.count(KEY_ANCHOR) != 1 or not key[key.index(KEY_ANCHOR) + len(KEY_ANCHOR):].lstrip().startswith(
            'invoke-interface {v0, p1, p2}, Lcom/android/server/input/InputManagerService$WindowManagerCallbacks;'
            '->interceptKeyBeforeQueueing(Landroid/view/KeyEvent;I)I'):
        raise Skip('interceptKeyBeforeQueueing 里找不到调用窗口策略的那两行')
    smali = smali.replace(body, body.replace(CALL, CALL + HOOK, 1), 1)
    return smali.replace(key, key.replace(KEY_ANCHOR, KEY_HOOK + KEY_ANCHOR, 1), 1)


def build(jar, out_jar, work):
    """Patched copy of jar at out_jar; returns what happened (for framework.json). out_jar is only written when
    patched. The work directory is removed afterwards, also on failure."""
    res = {'patched': False, 'source_sha256': hashlib.sha256(open(jar, 'rb').read()).hexdigest()}
    helpers = sorted(glob.glob(os.path.join(HELPER_DIR, 'TbPenHaptic*.smali')))
    if not any(os.path.basename(h) == 'TbPenHaptic.smali' for h in helpers):
        raise SourceError(f'{HELPER_DIR} 里没有 TbPenHaptic.smali')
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
                d.writestr('classes.dex', z.read(dex))
        dec = os.path.join(work, 'decoded')
        miuicamera.run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_jar], 'apktool 解包 services 的 dex')
        root = os.path.join(dec, 'smali')
        try:
            ims = os.path.join(root, IMS)
            if not os.path.isfile(ims):
                raise Skip(f'{dex} 里没有 {IMS}')
            for h in helpers:
                if os.path.exists(os.path.join(root, PKG, os.path.basename(h))):
                    raise Skip(f'{PKG}/{os.path.basename(h)} 已经存在')
            text = patch_ims(open(ims, encoding='utf-8').read())
        except Skip as e:
            res['reason'] = str(e)
            return res
        open(ims, 'w', encoding='utf-8').write(text)
        for h in helpers:
            shutil.copyfile(h, os.path.join(root, PKG, os.path.basename(h)))
        rebuilt = os.path.join(work, 'rebuilt.jar')
        miuicamera.run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包 services 的 dex')
        with zipfile.ZipFile(rebuilt) as r:
            new = r.read('classes.dex')
        if CLS.encode() not in new or b'00000006-000f-11e1-9ab4-0002a5d5c51b' not in new:
            raise SourceError('services：重新打包后的 dex 里没有 TbPenHaptic')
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
        res.update(patched=True, dex=dex, classes=len(helpers),
                   output_sha256=hashlib.sha256(open(out_jar, 'rb').read()).hexdigest(), tools=miuicamera.versions(t))
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)
