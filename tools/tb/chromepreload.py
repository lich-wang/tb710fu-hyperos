"""Route Chrome through HyperOS's existing copy-to-data preinstall path (#287).

On DEVICE_INITIAL_SDK_INT > 33, MiuiPreinstallHelper replaces PreinstallApp.
Its platform legacy list is empty in OS4.0.14: split-* alone does not copy APKs.
Register only the validated Chrome directory; leave copying, history, signature
and version checks to the original helper. No APK or native-library patching.
"""
import re

from .sources import SourceError

CLASS = 'com/android/server/pm/MiuiPlatformPreinstallConfig.smali'
MARK = 'tb710fuChromePreinstallPath'
STRATEGY = 'miui-platform-legacy-copy-v1'
LIST_METHOD = 'getLegacyPreinstallList(ZZ)Ljava/util/List;'
NEED_METHOD = 'needLegacyPreinstall(Ljava/lang/String;Ljava/lang/String;)Z'


def patch(smali, directory):
    if directory not in ('data-app/Chrome', 'data-app/split-Chrome'):
        raise SourceError('Chrome 预装目录未经核对')
    if MARK in smali:
        raise SourceError('Chrome 预装补丁已经存在：应从原始 miui-services.jar 重建')

    def method(name, expected):
        found = list(re.finditer(r'^\.method protected ' + re.escape(name) + r'\n.*?^\.end method$',
                                 smali, re.M | re.S))
        if len(found) != 1:
            raise SourceError(f'Chrome 预装：{name} 有 {len(found)} 处（应为 1）')
        body = found[0].group(0)
        # Ignore debug metadata, but require the exact audited empty implementation.
        body = re.sub(r'    \.annotation\b.*?    \.end annotation\n', '', body, flags=re.S)
        ops = [line.strip() for line in body.splitlines()[1:-1]
               if line.strip() and not line.lstrip().startswith(('.', '#'))]
        if ops != expected or body.count('    .locals 1\n') != 1:
            raise SourceError(f'Chrome 预装：{name} 不再是已核对的空实现，停止构建')
        return found[0].group(0)

    old_list = method(LIST_METHOD, [
        'new-instance v0, Ljava/util/ArrayList;',
        'invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V', 'return-object v0'])
    old_need = method(NEED_METHOD, ['const/4 v0, 0x0', 'return v0'])
    # This list is also used to suppress direct scans of the product copy, on every boot.
    new_list = old_list.replace('    .locals 1\n', '    .locals 2\n', 1).replace(
        '    return-object v0',
        '    invoke-static {}, Lcom/android/server/pm/MiuiPlatformPreinstallConfig;->' + MARK + '()Ljava/lang/String;\n'
        '    move-result-object v1\n'
        '    invoke-interface {v0, v1}, Ljava/util/List;->add(Ljava/lang/Object;)Z\n'
        '    return-object v0', 1)
    # Keep the platform decision consistent with its legacy list. In OS4.0.14,
    # needLegacyBatchPreinstall only consults the business/operator configs.
    new_need = old_need.replace('    const/4 v0, 0x0\n',
        '    invoke-static {}, Lcom/android/server/pm/MiuiPlatformPreinstallConfig;->' + MARK + '()Ljava/lang/String;\n'
        '    move-result-object v0\n'
        '    invoke-virtual {v0, p1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n'
        '    move-result v0\n'
        '    if-eqz v0, :cond_tb_chrome_no\n'
        '    const-string v0, "com.android.chrome"\n'
        '    invoke-virtual {v0, p2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n'
        '    move-result v0\n'
        '    return v0\n'
        '    :cond_tb_chrome_no\n'
        '    const/4 v0, 0x0\n', 1)
    helper = ('\n.method private static ' + MARK + '()Ljava/lang/String;\n'
              '    .locals 1\n'
              '    const-string v0, "/product/' + directory + '"\n'
              '    return-object v0\n.end method\n')
    return smali.replace(old_list, new_list, 1).replace(old_need, new_need, 1) + helper
