"""Show the Lenovo Tab Pen Plus as a connected stylus in Settings "Stylus and keyboard" (#215).

The Xiaomi system recognises a stylus only through InputDevice.isXiaomiStylus() (framework.jar): a fixed table of
Xiaomi vendor / product IDs, returning the stylus generation (e.g. 4 = Redmi Smart Pen, vendor 0x22 product 0x4e83),
0 for anything else. The Settings page (com.miui.securitycore, KeyBoardAndStylusSettingsActivity) asks it for every
input device and says "no stylus connected" while it is 0. The Lenovo Tab Pen Plus is a Bluetooth LE HID device
(vendor 0x17ef, product 0x617f; it draws through the touch screen, the Bluetooth part only carries its buttons and
the battery), so it is never listed. framework.jar is on the boot class path and SecurityCoreAdd is signed with the
platform key (shared uid system), so neither is patched.

Instead services.jar: InputManagerService.notifyInputDevicesChanged(InputDevice[]) gets every new device list from
the native input reader before system_server keeps it and hands it to the apps (getInputDevice / getInputDeviceIds,
over binder). It first calls the new class com.android.server.input.TbStylusIds (tools/tb/smali/TbStylusIds.smali),
which gives the Lenovo pen's InputDevice objects the IDs of the Redmi Smart Pen (generation 4). Settings picks the pen
drawing from the generation: 1 (and an unknown name) is the Xiaomi Focus Pen with three keys and a laser, 4 is the
plain pen with one rocker. No Xiaomi pen has a single key like the Lenovo one. From generation 3 the Xiaomi window
manager takes KEYCODE_BUTTON_STYLUS_PRIMARY and the stylus remote control reacts to PAGE_UP / PAGE_DOWN and keys
196 / 197; the Lenovo pen sends none of them. Only these Java objects change; the native input reader keeps the real IDs, so the Lenovo key layout
(Vendor_17ef_Product_617f.kl: back, screenshot, home, recents) still applies.

Like the other dex patches only the dex with InputManagerService goes through apktool (the new class is added to the
same dex); the jar is the original one entry by entry with only that dex replaced, then zipalign. When an anchor is
missing (another Xiaomi version) nothing is patched and framework.json says why.
"""
import hashlib, os, re, shutil, zipfile

from . import miuicamera
from .sources import SourceError

IMS = 'com/android/server/input/InputManagerService.smali'
NEW = 'com/android/server/input/TbStylusIds.smali'
HELPER_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smali', 'TbStylusIds.smali')
METHOD = '.method private notifyInputDevicesChanged([Landroid/view/InputDevice;)V'
# the first instruction: the Xiaomi keyboard filter gets the list from p1 (the new class changes the objects in place)
ANCHOR = ('    invoke-static {}, Lcom/android/server/input/InputManagerServiceStub;->getInstance()'
          'Lcom/android/server/input/InputManagerServiceStub;\n')
HOOK = '    invoke-static {p1}, Lcom/android/server/input/TbStylusIds;->mark([Landroid/view/InputDevice;)V\n\n'


class Skip(Exception):
    """The anchors are not there: leave the jar as it is."""


def patch_ims(smali):
    """InputManagerService.notifyInputDevicesChanged(InputDevice[]): call TbStylusIds.mark(devices) first."""
    if 'TbStylusIds' in smali:
        raise Skip('InputManagerService 已经打过补丁')
    if smali.count(METHOD) != 1:
        raise Skip(f'{METHOD} 有 {smali.count(METHOD)} 处（应为 1）')
    start = smali.index(METHOD)
    end = smali.index('.end method', start)
    body = smali[start:end]
    if body.count(ANCHOR) != 1:
        raise Skip('notifyInputDevicesChanged 里找不到 InputManagerServiceStub.getInstance()（不是核对过的版本）')
    if not re.search(r'(?m)^    \.param p1, "inputDevices"    # \[Landroid/view/InputDevice;$', body):
        raise Skip('notifyInputDevicesChanged 的参数不是 inputDevices')
    at = start + body.index(ANCHOR)
    return smali[:at] + HOOK + smali[at:]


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
                   and b'notifyInputDevicesChanged' in z.read(n)]
            if len(hit) != 1:
                res['reason'] = f'含 InputManagerService.notifyInputDevicesChanged 的 dex 有 {len(hit)} 个（应为 1）'
                return res
            dex = hit[0]
            dex_jar = os.path.join(work, 'dex-only.jar')
            with zipfile.ZipFile(dex_jar, 'w', zipfile.ZIP_STORED) as d:
                d.writestr('classes.dex', z.read(dex))     # one dex: apktool decodes it into smali/
        dec = os.path.join(work, 'decoded')
        miuicamera.run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_jar], 'apktool 解包 services 的 dex')
        root = os.path.join(dec, 'smali')
        try:
            if os.path.exists(os.path.join(root, NEW)):
                raise Skip(f'{NEW} 已经存在')
            helper = os.path.join(root, IMS)
            if not os.path.isfile(helper):
                raise Skip(f'{dex} 里没有 {IMS}')
            text = patch_ims(open(helper, encoding='utf-8').read())
        except Skip as e:
            res['reason'] = str(e)
            return res
        open(helper, 'w', encoding='utf-8').write(text)
        shutil.copyfile(HELPER_SRC, os.path.join(root, NEW))
        rebuilt = os.path.join(work, 'rebuilt.jar')
        miuicamera.run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包 services 的 dex')
        with zipfile.ZipFile(rebuilt) as r:
            new = r.read('classes.dex')
        if b'Lcom/android/server/input/TbStylusIds;' not in new or b'Lenovo pen as Xiaomi stylus: ' not in new:
            raise SourceError('services：重新打包后的 dex 里没有 TbStylusIds')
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
