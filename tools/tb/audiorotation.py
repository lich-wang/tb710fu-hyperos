"""Tell the Lenovo audio HAL the screen orientation, as the Lenovo stock system does, so left and right stay left
and right when the tablet is held upside down in landscape.

The tablet has four speakers (Lenovo PSREF: 2 tweeters, 2 woofers), each with its own Awinic aw882xx amplifier. The
output stream is stereo. The Lenovo audio HAL (audio.primary.pineapple.so + PAL) takes the screen orientation as
AOSP's "rotation=<degrees>" and Lenovo's own "screen_rotation=<degrees>" (both through AudioSystem.setParameters).
"screen_rotation=" goes to the Lenovo PAL function pal_set_degree: it accepts only 0 and 180 (the two landscape
orientations; 180 makes the Awinic DSP swap the channels, aw_ar_dsp_write_spin) and refuses 90 / 270 (portrait,
"screen_rotation set error", the same on Lenovo stock). It keeps the last value and applies it again when a stream
starts or changes device, so a value sent while nothing plays is not lost.
The Lenovo stock AudioService turns rotation monitoring on when the ZUI feature ZuiChannelRotation is enabled
(AudioService.mMonitorRotation), and its RotationHelper then sends both on every display rotation change:
publishRotation (AOSP, "rotation=") and publishRotationEx ("screen_rotation=", display rotation 0 -> 270,
1 -> 0, 2 -> 90, 3 -> 180). The Xiaomi AudioService is AOSP here: rotation monitoring only with
ro.audio.monitorRotation=true (not set), and no "screen_rotation" at all, so the HAL always stays at 0.

So the framework step sets ro.audio.monitorRotation=true in the system build.prop (framework.system_prop) and
patches services.jar: RotationHelper.publishRotation(int), which gets the display rotation on every change, first
calls the new class com.android.server.audio.TbAudioRotation (tools/tb/smali/TbAudioRotation.smali), which sends
Lenovo's "screen_rotation=" with Lenovo's mapping and never throws. The property is only set when the jar is patched.

Like the other dex patches only the dex with RotationHelper goes through apktool (the new class is added to the same
dex); the jar is the original one entry by entry with only that dex replaced, then zipalign. When an anchor is missing
(another Xiaomi version) nothing is patched and framework.json says why.
"""
import hashlib, os, re, shutil, zipfile

from . import miuicamera
from .sources import SourceError

PROP = 'ro.audio.monitorRotation=true'
HELPER = 'com/android/server/audio/RotationHelper.smali'
NEW = 'com/android/server/audio/TbAudioRotation.smali'
HELPER_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smali', 'TbAudioRotation.smali')
METHOD = '.method private static publishRotation(I)V'
ANCHOR = '    packed-switch p0, :pswitch_data_0\n'
HOOK = '    invoke-static {p0}, Lcom/android/server/audio/TbAudioRotation;->publish(I)V\n\n'
MONITOR = 'ro.audio.monitorRotation'


class Skip(Exception):
    """The anchors are not there: leave the jar as it is."""


def patch_helper(smali):
    """RotationHelper.publishRotation(int): call TbAudioRotation.publish(rotation) before the AOSP mapping."""
    if 'TbAudioRotation' in smali:
        raise Skip('RotationHelper 已经打过补丁')
    if smali.count(METHOD) != 1:
        raise Skip(f'{METHOD} 有 {smali.count(METHOD)} 处（应为 1）')
    start = smali.index(METHOD)
    end = smali.index('.end method', start)
    body = smali[start:end]
    if body.count(ANCHOR) != 1:
        raise Skip('publishRotation 开头不是 packed-switch p0（不是核对过的版本）')
    if not re.search(r'(?m)^    \.param p0, "rotation"    # I$', body):
        raise Skip('publishRotation 的参数不是 rotation')
    at = start + body.index(ANCHOR)
    return smali[:at] + HOOK + smali[at:]


def check_service(dex):
    """The Xiaomi AudioService turns rotation monitoring on from ro.audio.monitorRotation (AOSP)."""
    if MONITOR.encode() not in dex or b'mMonitorRotation' not in dex:
        raise Skip(f'services 的 AudioService 不按 {MONITOR} 开旋转监听（不是核对过的版本）')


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
            hit = [n for n in dexes if b'Lcom/android/server/audio/RotationHelper;' in z.read(n)
                   and b'publishRotation' in z.read(n)]
            if len(hit) != 1:
                res['reason'] = f'含 RotationHelper.publishRotation 的 dex 有 {len(hit)} 个（应为 1）'
                return res
            dex = hit[0]
            try:
                check_service(b''.join(z.read(n) for n in dexes))
            except Skip as e:
                res['reason'] = str(e)
                return res
            dex_jar = os.path.join(work, 'dex-only.jar')
            with zipfile.ZipFile(dex_jar, 'w', zipfile.ZIP_STORED) as d:
                d.writestr('classes.dex', z.read(dex))     # one dex: apktool decodes it into smali/
        dec = os.path.join(work, 'decoded')
        miuicamera.run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_jar], 'apktool 解包 services 的 dex')
        root = os.path.join(dec, 'smali')
        try:
            if os.path.exists(os.path.join(root, NEW)):
                raise Skip(f'{NEW} 已经存在')
            helper = os.path.join(root, HELPER)
            if not os.path.isfile(helper):
                raise Skip(f'{dex} 里没有 {HELPER}')
            text = patch_helper(open(helper, encoding='utf-8').read())
        except Skip as e:
            res['reason'] = str(e)
            return res
        open(helper, 'w', encoding='utf-8').write(text)
        shutil.copyfile(HELPER_SRC, os.path.join(root, NEW))
        rebuilt = os.path.join(work, 'rebuilt.jar')
        miuicamera.run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包 services 的 dex')
        with zipfile.ZipFile(rebuilt) as r:
            new = r.read('classes.dex')
        if b'Lcom/android/server/audio/TbAudioRotation;' not in new or b'screen_rotation=270' not in new:
            raise SourceError('services：重新打包后的 dex 里没有 TbAudioRotation')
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
