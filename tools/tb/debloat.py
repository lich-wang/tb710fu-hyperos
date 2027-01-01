"""Optional trimming of the Xiaomi OS preinstalls (framework --debloat), and optional browsers in place of the
Xiaomi browser (framework --edge-apk / --chrome-apk).

Nothing here changes the default build. Removing a folder only shrinks the image: the partitions are sized to their
contents, so /data does not grow. What it saves is the first-boot installs of the data-app packages and the
background processes of the system apps (Xiao Ai alone keeps two processes of about 500 MB PSS together).

Each group lists product folders. A folder this Xiaomi version does not have is reported and skipped, so a newer
build that renamed or dropped an app still builds.
"""
import os
import re
import subprocess
import zipfile

from . import chrome, miuicamera
from .backup import file_sha256
from .sources import SourceError

# (group, Chinese label, default, note, product folders)
GROUPS = (
    ('xiaoai', '小爱同学（语音助手、唤醒词、语音引擎）', True,
     '原装键盘的 AI 键默认打开小爱，删掉后 AI 键没有反应',
     ('priv-app/VoiceAssistAndroidT', 'app/VoiceTrigger', 'data-app/VoiceAssistProxy',
      'data-app/MIUIXiaoAiSpeechEngine', 'overlay/VoiceAssistAndroidOverlay')),
    ('tracking', '小米统计上报、系统广告服务（AnalyticsCore、MSA）', True,
     '两个常驻后台进程：AnalyticsCore 给小米上报使用统计，MSA 给系统应用拉广告（开屏、推荐位）',
     ('app/AnalyticsCore', 'app/MSA')),
    ('familyguard', '儿童空间、家人守护', True,
     '家人守护是小米账号远程管控孩子设备（定位、使用时长）的服务，和儿童空间配套',
     ('priv-app/kidspace', 'app/MIUIgreenguard')),
    ('thirdparty', '第三方推广应用（网易云音乐、七猫小说、画世界 Pro、讯飞输入法）', True,
     '搜狗输入法和百度输入法保留：百度输入法提供随手写的手写识别',
     ('data-app/com.netease.cloudmusic', 'data-app/com.kmxs.reader', 'data-app/net.huanci.hsjpro',
      'data-app/iFlytekIME')),
    ('xiaomi', '小米服务（商城、钱包、会员、换机、遥控器、游戏中心、多看阅读、邮箱、黄页、问题反馈）', True,
     '这台平板没有红外和 NFC；黄页做来电识别，平板不能打电话',
     ('data-app/MiShop', 'data-app/MIpayPad_NO_NFC', 'data-app/OS4VipAccountPad', 'data-app/MIUIHuanji',
      'data-app/XMRemoteController', 'data-app/MiRemoteControl', 'data-app/MIUIGameCenterPad',
      'data-app/MIUIDuokanReaderPad', 'data-app/MIUIEmail', 'priv-app/MIUIYellowPagePad', 'app/MiBugReportOS4')),
    ('games', '小米小游戏、小米游戏 SDK 服务', False,
     '小米渠道版游戏（“小米版”“小米服”）登录和支付要用游戏 SDK 服务，删了这类游戏进不去',
     ('priv-app/MiniGameService', 'priv-app/MiGameCenterSDKService')),
    ('pc', 'PC 模式应用（WPS PC 版、CAD 看图、CAJ 阅读器）', False,
     '只在小米 PC 模式里用，体积最大（约 1.3 GB）',
     ('data-app/WpsLauncher', 'data-app/CadLauncher', 'data-app/CAJLauncher')),
)
DEFAULT = tuple(g[0] for g in GROUPS if g[2])
NAMES = tuple(g[0] for g in GROUPS)

BROWSER_DIR = 'priv-app/MIUIBrowserPad'
EDGE_DIR = 'data-app/MicrosoftEdge'
EDGE_PACKAGE = 'com.microsoft.emmx'
EDGE_META_FROM = 'data-app/MIUICalculator'     # an ordinary data-app: user-removable, updated by the app store
# SHA-256 of the Edge for Android signing certificate, read from Edge 159.0.4402.72 of the Xiaomi app store
# (CN=Microsoft Corporation Third Party Marketplace (Do Not Trust), OU=Microsoft Edge for Android). The Google Play
# build was not checked; add its digest here once read from a genuine copy.
EDGE_SIGNERS = ('01e1999710a82c2749b4d50c445dc85d670b6136089d0a766a73827c82a1eac9',)


def parse(spec):
    """'' / None -> no trimming; 'default' / 'all' -> those groups; a list of group names adds them. A list that starts
    with '+x' / '-x' is relative to the default groups ('-xiaoai' = the default groups without xiaoai)."""
    if not spec:
        return ()
    items = [s.strip() for s in spec.split(',') if s.strip()]
    want = list(DEFAULT) if items and items[0][:1] in '+-' else []
    for item in items:
        sign, name = (item[0], item[1:]) if item[:1] in '+-' else ('+', item)
        if name in ('default', 'all') and sign == '+':
            names = DEFAULT if name == 'default' else NAMES
        elif name in NAMES:
            names = (name,)
        else:
            raise SourceError(f'--debloat：不认识“{item}”，可选 default、all、{"、".join(NAMES)}（可加 +/-）')
        for n in names:
            if sign == '+' and n not in want:
                want.append(n)
            elif sign == '-' and n in want:
                want.remove(n)
    return tuple(g for g in NAMES if g in want)


def describe():
    lines = []
    for name, label, default, note, dirs in GROUPS:
        lines.append(f'  {name:12}{"[默认]" if default else "      "} {label}：{note}')
    return '\n'.join(lines)


def apply(P, groups, rmtree):
    """Remove the folders of `groups` from the product stage. Returns {group: {'removed': [...], 'missing': [...]}}."""
    done = {}
    for name, label, default, note, dirs in GROUPS:
        if name not in groups:
            continue
        r = done[name] = {'label': label, 'removed': [], 'missing': []}
        for d in dirs:
            path = os.path.join(P.root, d)
            if os.path.isdir(path):
                rmtree(path)
                r['removed'].append(d)
            else:
                r['missing'].append(d)
    return done


def check_edge(apk):
    """The APK must be a signed Microsoft Edge (package com.microsoft.emmx). Returns (version, signer sha256).

    There is no official direct download: Microsoft's page sends Android to Google Play. The file comes from the
    user (for example `adb shell pm path com.microsoft.emmx` + `adb pull` on a phone that has Edge from a store).
    """
    if not os.path.isfile(apk):
        raise SourceError(f'--edge-apk：没有这个文件 {apk}')
    try:
        with zipfile.ZipFile(apk) as z:
            if 'AndroidManifest.xml' not in z.namelist():
                raise SourceError(f'--edge-apk：{apk} 不是 APK（没有 AndroidManifest.xml）')
            libs = sorted({n.split('/')[1] for n in z.namelist() if n.startswith('lib/') and n.count('/') >= 2})
    except zipfile.BadZipFile:
        raise SourceError(f'--edge-apk：{apk} 不是 APK')
    if 'arm64-v8a' not in libs:
        raise SourceError('--edge-apk：这个 APK 里没有 arm64-v8a 原生库' + (f'（只有 {"、".join(libs)}）' if libs else
                          '：多半是从 Google Play 拆分安装导出的 base.apk，库在另外的 split 里；'
                          '要完整的单个 APK（例如小米应用商店装的 Edge 导出的 base.apk）'))
    aapt2, apksigner = miuicamera.find('aapt2'), miuicamera.find('apksigner')
    if not aapt2 or not apksigner:
        raise SourceError('--edge-apk：核对 APK 要 aapt2 和 apksigner（Android SDK build-tools），先按 doctor 的提示装好')
    env = miuicamera.tool_env()
    badging = subprocess.run([aapt2, 'dump', 'badging', apk], capture_output=True, text=True, env=env)
    m = re.search(r"package: name='([^']+)'.*?versionName='([^']*)'", badging.stdout)
    if not m or m.group(1) != EDGE_PACKAGE:
        raise SourceError(f'--edge-apk：包名是 {m.group(1) if m else "?"}，不是 Microsoft Edge（{EDGE_PACKAGE}）')
    if re.search(r"^split:|split='", badging.stdout, re.M):
        raise SourceError('--edge-apk：这是拆分包的一部分，要完整的单个 APK（base.apk 不带 split_*.apk 才能用）')
    v = subprocess.run([apksigner, 'verify', '--print-certs', apk], capture_output=True, text=True, env=env)
    if v.returncode:
        raise SourceError(f'--edge-apk：签名校验失败：{(v.stderr or v.stdout).strip()[:300]}')
    sigs = re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})', v.stdout)
    if len(sigs) != 1 or sigs[0] not in EDGE_SIGNERS:
        raise SourceError(f'--edge-apk：签名证书不是微软 Edge 的（{"、".join(sigs) or "读不到"}）')
    return m.group(2), sigs[0]


def add_edge(P, meta, apk, rmtree):
    """Replace the Xiaomi browser with Edge as a data-app: installed on first boot, removable, updated by a store."""
    import shutil
    if EDGE_META_FROM not in meta['product'] or EDGE_META_FROM + '/MIUICalculator.apk' not in meta['product']:
        raise SourceError(f'product 里没有 {EDGE_META_FROM}：借不到 data-app 的元数据，这个小米版本没核对过')
    version, digest = check_edge(apk)
    gone = os.path.isdir(os.path.join(P.root, BROWSER_DIR))
    if gone:
        rmtree(os.path.join(P.root, BROWSER_DIR))
    d = os.path.join(P.root, EDGE_DIR)
    os.makedirs(d, exist_ok=True)
    shutil.copyfile(apk, os.path.join(d, 'MicrosoftEdge.apk'))
    P.add(EDGE_DIR, meta['product'][EDGE_META_FROM], 0o040755)
    P.add(EDGE_DIR + '/MicrosoftEdge.apk', meta['product'][EDGE_META_FROM + '/MIUICalculator.apk'], 0o100644)
    return {'version': version, 'signer_sha256': digest, 'browser_removed': gone,
            'size': os.path.getsize(apk), 'sha256': file_sha256(apk)}


def check_chrome(apk):
    """Check the complete signed Chrome input before image extraction."""
    return chrome.check(apk)


def add_chrome(P, meta, apk, rmtree):
    """Stage Chrome as a removable data-app, using MIUI split-* discovery for clusters."""
    return chrome.add(P, meta, apk, rmtree)
