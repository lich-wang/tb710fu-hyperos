"""Microphone mute key on the Lenovo keyboard (#171).

The keyboard layouts framework generates (#135) turn the key into KEYCODE_MUTE (91). AOSP PhoneWindowManager already
handles that key outside calls: interceptKeyBeforeQueueing -> toggleMicrophoneMuteFromKey() flips the software
microphone privacy toggle (SensorPrivacyManager, the same state as the quick settings / privacy toggle) and shows the
framework's own toast (mic_access_off_toast / mic_access_on_toast, localised). It does so only when
SensorPrivacyManager.supportsSensorToggle(MICROPHONE) is true, which reads framework-res config_supportsMicToggle:
false in the Xiaomi Pad 8 framework-res (yupei has no keyboard with this key), true in Lenovo's (ZUXOS 1.5.04.495,
whose own keyboard policy toggles the same SensorPrivacyManager state).

So framework adds a static overlay to /product/overlay that only sets config_supportsMicToggle to true, as Lenovo's
framework-res does; nothing in services.jar changes. The Xiaomi product already has
AospFrameworkResOverlay.apk (android.aosp.overlay, priority 1000) setting it to false: ours sits in the same partition
with priority 2000 and wins; any other overlay that could override it stops the build. Built with the brightness overlay's packaging (tb/brightness.py).
"""
import os, re, shutil, tempfile, zipfile
import xml.etree.ElementTree as ET

from . import brightness, miuicamera
from .sources import SourceError

ANDROID_NS = '{http://schemas.android.com/apk/res/android}'
KEY = 'config_supportsMicToggle'
NAME = 'TB710FUMicToggleOverlay'
APK = f'overlay/{NAME}.apk'
PACKAGE = 'org.tb710fu.overlay.mictoggle'
BOOLS = ('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
         f'    <bool name="{KEY}">true</bool>\n</resources>\n')


def mentions_key(apk):
    """True when an APK's resource table names the key (cheap check, UTF-8 or UTF-16 key pool)."""
    try:
        with zipfile.ZipFile(apk) as z:
            arsc = z.read('resources.arsc')
    except (zipfile.BadZipFile, KeyError, OSError):
        return False
    return KEY.encode() in arsc or KEY.encode('utf-16-le') in arsc


def others(roots):
    """Overlay APKs under the given overlay folders that also name the key (they could override ours)."""
    hits = []
    for root in roots:
        for r, _, files in os.walk(root):
            for n in sorted(files):
                p = os.path.join(r, n)
                if n.endswith('.apk') and not os.path.islink(p) and n != NAME + '.apk' and mentions_key(p):
                    hits.append(p)
    return sorted(hits)


def decode(apk, work):
    """(targetPackage, priority, value) of an overlay that names the key; value None when res/values does not set it
    (only set in a qualified folder) and priority None when it cannot be read."""
    t = miuicamera.tools()
    dec = os.path.join(work, 'probe')
    shutil.rmtree(dec, ignore_errors=True)
    miuicamera.run([t['apktool'], 'd', '-f', '-s', '-o', dec, apk], f'apktool 解包 {os.path.basename(apk)}')
    man = ET.parse(os.path.join(dec, 'AndroidManifest.xml')).getroot().find('overlay')
    target = None if man is None else man.get(ANDROID_NS + 'targetPackage')
    try:
        priority = int(man.get(ANDROID_NS + 'priority', '0'), 0) if man is not None else None
    except ValueError:
        priority = None
    value, res = None, os.path.join(dec, 'res')
    for folder in sorted(os.listdir(res)) if os.path.isdir(res) else []:
        path = os.path.join(res, folder, 'bools.xml')
        if os.path.isfile(path):
            for el in ET.parse(path).getroot():
                if el.tag == 'bool' and el.get('name') == KEY:
                    if folder != 'values':
                        return target, priority, 'qualified:' + folder
                    value = (el.text or '').strip()
    shutil.rmtree(dec, ignore_errors=True)
    return target, priority, value


def check_others(product_overlays, system_ext_overlays):
    """Overlays that also set the key: fine when they say true, or when they are in product with a lower priority than
    ours (same partition: the higher priority wins; system_ext overlays outrank product ones). Returns the notes for
    the change list; raises when one could override ours."""
    notes = []
    with tempfile.TemporaryDirectory() as work:
        for part, root in (('product', product_overlays), ('system_ext', system_ext_overlays)):
            for apk in others([root]):
                name = f'{part}/{os.path.relpath(apk, os.path.dirname(root))}'
                target, priority, value = decode(apk, work)
                if target != 'android' or value is None:
                    continue
                if value == 'true':
                    notes.append(f'{name} 也设为 true')
                elif part == 'product' and priority is not None and priority < brightness.DEFAULT_PRIORITY \
                        and not value.startswith('qualified:'):
                    notes.append(f'盖过 {name}（{value}，priority={priority}）')
                else:
                    raise SourceError(f'{name} 把 {KEY} 设为 {value}（priority={priority}），可能盖过本项目的 overlay：'
                                      '这个小米版本没核对过（#171）')
    return notes


def build():
    """Signed overlay APK (bytes); read back with apktool: exactly one bool, the key, true."""
    t = miuicamera.tools()
    with tempfile.TemporaryDirectory() as work:
        signed = brightness.package_overlay(NAME, PACKAGE, {'bools.xml': BOOLS}, work, what='麦克风开关 overlay')
        dec = os.path.join(work, 'check')
        miuicamera.run([t['apktool'], 'd', '-f', '-s', '-o', dec, signed], 'apktool 核对麦克风开关 overlay')
        values = os.path.join(dec, 'res', 'values')
        got = sorted(os.listdir(values)) if os.path.isdir(values) else []   # apktool adds public.xml (resource ids)
        text = open(os.path.join(values, 'bools.xml'), encoding='utf-8').read() if 'bools.xml' in got else ''
        if sorted(set(got) - {'public.xml'}) != ['bools.xml']:
            text = ''
        if re.findall(r'<bool name="([^"]+)">([^<]*)</bool>', text) != [(KEY, 'true')]:
            raise SourceError(f'麦克风开关 overlay：读回的资源不对（{got}）')
        man = open(os.path.join(dec, 'AndroidManifest.xml'), encoding='utf-8').read()
        if f'package="{PACKAGE}"' not in man or 'android:targetPackage="android"' not in man \
                or 'android:isStatic="true"' not in man:
            raise SourceError('麦克风开关 overlay：读回的 AndroidManifest.xml 不对')
        with open(signed, 'rb') as f:
            return f.read()
