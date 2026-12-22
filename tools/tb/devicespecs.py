"""Show the Lenovo tablet's own specifications on the Settings "My device" page instead of Xiaomi Pad 8's (#192).

The page (Settings, DeviceBasicInfoPresenter) shows processor, battery, rear camera, screen size and resolution
from two JSON documents that Xiaomi's server returns for the device (by the Xiaomi Pad 8 identity this system
carries): port.sec.miui.com/myDevClound/devInfoNew ("BasicItems") and /myDevClound/allparamInfo ("camera").
Settings does not fetch them itself: it binds com.android.htmlviewer's MiuiDeviceInfoService (request type 0 and 1),
whose HttpUtils posts the request on an AsyncTask and hands the response text back unchanged; Settings keeps it in
its device_params_pref for 8 hours (or until the language changes) and asks again after that. Memory is filled in
locally by Settings (the item with Index 5 and an empty summary).

So HTMLViewer answers those two requests itself: HttpUtils$HttpAsynctask.doInBackground first asks the new class
com.android.settings.util.TbDeviceSpecs, which returns the Lenovo documents for exactly those two paths (do_post or
do_get) and null for everything else (other cloud requests go out as before). The answer still goes back through
onPostExecute on the main thread, like a network response. The JSON has the shape of the server's (as cached on a
tablet, see #192), in Chinese when the system language is Chinese, else in English.

HTMLViewer is signed with a Xiaomi key that is not the platform key and has no shared user id; like the Xiaomi camera
it is re-signed with the AOSP test key (Settings holds its signature|privileged permission as a privileged app).
Only the patched dex goes through apktool (see miuicamera.build). When an anchor is missing (another Xiaomi version)
nothing is patched and framework.json says why.
"""
import hashlib, json, os, re, shutil, zipfile

from . import miuicamera
from .sources import SourceError

REL = 'system/priv-app/HTMLViewer/HTMLViewer.apk'
TASK = 'com/android/settings/util/HttpUtils$HttpAsynctask.smali'
NEW = 'com/android/settings/util/TbDeviceSpecs.smali'
METHOD = '.method protected varargs doInBackground([Ljava/lang/String;)Ljava/lang/Object;'
HOOK = ('\n    invoke-static {p1}, Lcom/android/settings/util/TbDeviceSpecs;->answer([Ljava/lang/String;)Ljava/lang/String;\n\n'
        '    move-result-object v0\n\n'
        '    if-eqz v0, :tb710fu_cloud\n\n'
        '    return-object v0\n\n'
        '    :tb710fu_cloud\n')
# the request paths of HttpUtils (their host is base64 in the dex: port.sec.miui.com)
BASIC_PATH = '/myDevClound/devInfoNew'
CAMERA_PATH = '/myDevClound/allparamInfo'

# Lenovo Xiaoxin Pad Pro GT (TB710FU). Market name: the Lenovo vendor's ro.vendor.config.lgsi.market_name /
# en.market_name; screen size: its ro.vendor.config.lgsi.screen_size; the rest from Lenovo's specifications and the
# tablet itself (3200x2000 panel; rear 13 MP + 2 MP GC02M1 macro, #169; front 13 MP lce_gc13a2).
MARKETNAME = '联想小新平板Pro GT'
SPECS = {
    'zh': [('处理器', '高通第三代骁龙®8移动平台'), ('电池容量', '8860mAh(typ)'), ('后置摄像头', '13MP+2MP'),
           ('屏幕尺寸', '11.1″'), ('分辨率', '3200*2000'), ('运行内存', '')],
    'en': [('Processor', 'Snapdragon® 8 Gen 3 Mobile Platform'), ('Battery', '8860mAh (typ)'),
           ('Rear camera', '13MP+2MP'), ('Screen size', '11.1″'), ('Resolution', '3200*2000'), ('RAM', '')],
}
CAMERA = {'front_camera': '13MP', 'rear_camera': '13MP+2MP'}


def basic_json(lang):
    """The devInfoNew answer: BasicItems in the order and with the Index values Settings lays out (5 = memory, which
    Settings fills in itself)."""
    items = [{'Title': t, 'Summary': s, 'Index': str(i)} for i, (t, s) in enumerate(SPECS[lang])]
    return json.dumps({'Mishop': {'RightValue': '', 'ShowRedDot': 'false', 'Url': ''}, 'BasicInfoToggle': '1',
                       'BasicItems': items}, ensure_ascii=False, separators=(',', ':'))


def camera_json():
    return json.dumps({'data': {'BasicInfoToggle': '1', 'camera': CAMERA}, 'status': 'true'},
                      ensure_ascii=False, separators=(',', ':'))


def smali_str(s):
    """A smali string literal for s (escapes, everything outside ASCII as \\uXXXX)."""
    out = []
    for c in s:
        if c in '\\"':
            out.append('\\' + c)
        elif 0x20 <= ord(c) < 0x7f:
            out.append(c)
        elif ord(c) <= 0xffff:
            out.append(f'\\u{ord(c):04x}')
        else:
            raise SourceError(f'规格文字里有 BMP 以外的字符：{c!r}')
    return '"' + ''.join(out) + '"'


def helper_smali():
    return f""".class public final Lcom/android/settings/util/TbDeviceSpecs;
.super Ljava/lang/Object;
.source "TbDeviceSpecs.java"


# TB710FU (#192): HttpUtils$HttpAsynctask.doInBackground asks here first. The Lenovo specifications for the two
# device-info requests of Settings' "My device" page, null for every other request (which then goes out as before).
.method public static answer([Ljava/lang/String;)Ljava/lang/String;
    .locals 4

    const/4 v3, 0x0

    if-eqz p0, :none

    array-length v0, p0

    const/4 v1, 0x2

    if-lt v0, v1, :none

    const/4 v0, 0x0

    aget-object v0, p0, v0

    const-string v1, "do_post"

    invoke-virtual {{v1, v0}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :request

    const-string v1, "do_get"

    invoke-virtual {{v1, v0}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :none

    :request
    const/4 v0, 0x1

    aget-object v0, p0, v0

    if-eqz v0, :none

    invoke-static {{v0}}, Landroid/net/Uri;->parse(Ljava/lang/String;)Landroid/net/Uri;

    move-result-object v0

    invoke-virtual {{v0}}, Landroid/net/Uri;->getPath()Ljava/lang/String;

    move-result-object v0

    if-eqz v0, :none

    const-string v1, "{BASIC_PATH}"

    invoke-virtual {{v1, v0}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :camera

    const-string v1, "TbDeviceSpecs"

    const-string v2, "answered {BASIC_PATH} with the Lenovo specifications"

    invoke-static {{v1, v2}}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    invoke-static {{}}, Ljava/util/Locale;->getDefault()Ljava/util/Locale;

    move-result-object v1

    invoke-virtual {{v1}}, Ljava/util/Locale;->getLanguage()Ljava/lang/String;

    move-result-object v1

    const-string v2, "zh"

    invoke-virtual {{v2, v1}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :basic_en

    const-string v0, {smali_str(basic_json('zh'))}

    return-object v0

    :basic_en
    const-string v0, {smali_str(basic_json('en'))}

    return-object v0

    :camera
    const-string v1, "{CAMERA_PATH}"

    invoke-virtual {{v1, v0}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :none

    const-string v1, "TbDeviceSpecs"

    const-string v2, "answered {CAMERA_PATH} with the Lenovo specifications"

    invoke-static {{v1, v2}}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    const-string v0, {smali_str(camera_json())}

    return-object v0

    :none
    return-object v3
.end method
"""


class Skip(Exception):
    """The anchors are not there: leave the APK as it is."""


def patch_task(text):
    """HttpAsynctask.doInBackground: ask TbDeviceSpecs first (v0 is set before it is read in the original body)."""
    if text.count(METHOD) != 1:
        raise Skip(f'HttpAsynctask 里 doInBackground([String]) 有 {text.count(METHOD)} 个（应为 1）')
    if 'TbDeviceSpecs' in text:
        raise Skip('HttpAsynctask 已经打过补丁')
    start = text.index(METHOD)
    body = text[start:text.index('.end method', start)]
    m = re.search(r'^    \.locals (\d+)\n', body, re.M)
    if not m or int(m.group(1)) < 1:
        raise Skip('doInBackground 的 .locals 不对')
    first = re.search(r'^    (?![.#:])\S', body[m.end():], re.M)
    if not first or not re.match(r'    const/4 v0, 0x0\n', body[m.end() + first.start():]):
        raise Skip('doInBackground 开头不是 const/4 v0, 0x0（不是核对过的版本）')
    for path in ('"do_post"', '"do_get"'):
        if path not in body:
            raise Skip(f'doInBackground 里没有 {path}')
    at = start + m.end()
    # after .locals and any .param / annotation lines, before the first instruction
    at += first.start()
    return text[:at] + HOOK.lstrip('\n') + '\n' + text[at:]


def check_paths(decoded):
    """HttpUtils still requests the two paths (the answer is keyed on them)."""
    hits = [p for p in glob_smali(decoded, 'com/android/settings/util/HttpUtils.smali')]
    if len(hits) != 1:
        raise Skip(f'HttpUtils.smali 有 {len(hits)} 个（应为 1）')
    text = open(hits[0], encoding='utf-8').read()
    for p in (BASIC_PATH, CAMERA_PATH):
        if f'"{p}"' not in text:
            raise Skip(f'HttpUtils 里没有请求路径 {p}')
    return hits[0]


def glob_smali(decoded, rel):
    return sorted(os.path.join(decoded, d, rel) for d in os.listdir(decoded)
                  if d.startswith('smali') and os.path.isfile(os.path.join(decoded, d, rel)))


def build(apk, out_apk, work):
    """Patched, aligned, test-key-signed copy of HTMLViewer.apk at out_apk. Returns what changed (framework.json);
    {'patched': False, 'reason': ...} when an anchor is missing (nothing written)."""
    t = miuicamera.tools()
    for n in ('testkey.pk8', 'testkey.x509.pem'):
        if not os.path.isfile(os.path.join(miuicamera.KEY_DIR, n)):
            raise SourceError(f'缺 tools/apksign/{n}（仓库自带，重新检出）')
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    try:
        return _build(t, apk, out_apk, work)
    except Skip as e:
        return {'patched': False, 'reason': str(e)}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _build(t, apk, out_apk, work):
    label = 'HTMLViewer'
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        if len(set(names)) != len(names):
            raise Skip('APK 里有重名的条目')
        dexes = [n for n in names if re.fullmatch(r'classes\d*\.dex', n)]
        dex_apk = os.path.join(work, 'dex-only.apk')
        with zipfile.ZipFile(dex_apk, 'w', zipfile.ZIP_DEFLATED) as d:
            for n in ['AndroidManifest.xml'] + dexes:
                d.writestr(n, z.read(n))
    dec = os.path.join(work, 'decoded')
    miuicamera.run([t['apktool'], 'd', '-r', '-f', '-o', dec, dex_apk], 'apktool 解包 HTMLViewer 的 dex')
    check_paths(dec)
    tasks = glob_smali(dec, TASK)
    if len(tasks) != 1:
        raise Skip(f'{TASK} 有 {len(tasks)} 个（应为 1）')
    task = tasks[0]
    task_rel = os.path.relpath(task, dec)
    if glob_smali(dec, NEW):
        raise Skip('APK 里已经有 TbDeviceSpecs')
    with open(task, encoding='utf-8') as f:
        text = f.read()
    with open(task, 'w', encoding='utf-8') as f:
        f.write(patch_task(text))
    new = os.path.join(dec, task_rel.split('/', 1)[0], NEW)      # same dex as the hooked class
    with open(new, 'w', encoding='utf-8') as f:
        f.write(helper_smali())
    rebuilt = os.path.join(work, 'rebuilt.apk')
    miuicamera.run([t['apktool'], 'b', '-o', rebuilt, dec], 'apktool 重新打包 HTMLViewer 的 dex')
    patched = {miuicamera._dex_of(task_rel)}
    with zipfile.ZipFile(rebuilt) as r:
        new_dex = {n: r.read(n) for n in patched}
    unsigned = os.path.join(work, 'unsigned.apk')
    miuicamera.repack(apk, unsigned, new_dex, label=label)
    with zipfile.ZipFile(apk) as z, zipfile.ZipFile(unsigned) as u:
        want = [n for n in z.namelist() if not miuicamera.SIGNATURE_FILES.match(n)]
        if u.namelist() != want or u.testzip() is not None:
            raise SourceError(f'{label}：重新打包后的条目和原 APK 对不上（或校验和不对）：不打补丁')
    aligned = os.path.join(work, 'aligned.apk')
    miuicamera.run([t['zipalign'], '-f', '-p', '4', unsigned, aligned], 'zipalign')
    signed = os.path.join(work, 'signed.apk')
    miuicamera.run([t['apksigner'], 'sign', '--v4-signing-enabled', 'false',
                    '--key', os.path.join(miuicamera.KEY_DIR, 'testkey.pk8'),
                    '--cert', os.path.join(miuicamera.KEY_DIR, 'testkey.x509.pem'), '--out', signed, aligned],
                   'apksigner 签名')
    miuicamera.run([t['apksigner'], 'verify', signed], 'apksigner 核对签名')
    with zipfile.ZipFile(apk) as z, zipfile.ZipFile(signed) as g:
        orig = {n for n in z.namelist() if not miuicamera.SIGNATURE_FILES.match(n)}
        got = {n for n in g.namelist() if not miuicamera.SIGNATURE_FILES.match(n)}
        if orig != got:
            raise SourceError(f'{label}：签名后的条目和原 APK 不一致：不打补丁')
        changed = sorted(n for n in orig if z.getinfo(n).CRC != g.getinfo(n).CRC)
        if set(changed) != patched:
            raise SourceError(f'{label}：内容变了的条目是 {changed}，应只有 {sorted(patched)}：不打补丁')
        dex_sha = {n: hashlib.sha256(g.read(n)).hexdigest() for n in sorted(patched)}
    shutil.copyfile(signed, out_apk)
    return {'patched': True, 'dex': dex_sha, 'hook': task_rel, 'tools': miuicamera.versions(t)}
