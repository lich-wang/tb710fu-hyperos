"""Chinese labels for the Xiaomi AI-key settings page (#188).

Enabling input_shortcut_support_ai_key makes HyperOS show its native
GestureShortcutAiKeySettingsActivity under Settings. In the official yupei
SecurityCoreAdd.apk (OS4.0.14.0.XPZCNXM), the string resources used only by
this page are still placeholders ("a", "a1", ...); MiuiSecurityCoreOverlay.apk
has dimens, drawables and raw resources but no string translations. So the
entry and its two dropdowns show only "a".

A static product overlay replaces the visible labels with the terms HyperOS
uses for the same actions. The values are default resources because the
tablet runs the zh-CN image (SecurityCoreAdd has no translated values for
these names in any locale). The action names come from ShortCutActionsUtils'
own function names in SecurityCoreAdd's code; the first row is
click_mi_ai_key and the second is long_press_mi_ai_key.

The Settings app itself has its own label for the row that opens this page:
com.android.settings:string/ai_key_settings is also the placeholder "a", so a
second small overlay targeting com.android.settings changes that menu row to
"AI键".
"""
from . import brightness
from .sources import SourceError

NAME = 'TB710FUAIKeyChineseOverlay'
APK = f'overlay/{NAME}.apk'
PACKAGE = 'org.tb710fu.overlay.aikeyzh'
TARGET = 'com.miui.securitycore'
PRIORITY = 2000

SETTINGS_NAME = 'TB710FUAIKeySettingsChineseOverlay'
SETTINGS_APK = f'overlay/{SETTINGS_NAME}.apk'
SETTINGS_PACKAGE = 'org.tb710fu.overlay.aikeyzh.settings'
SETTINGS_TARGET = 'com.android.settings'
SETTINGS_LABELS = {'ai_key_settings': '联想键盘AI键自定义设置'}

# Only the resources shown by GestureShortcutAiKeySettingsActivity for the
# zh-CN layout (click: launch_ai_memory / none; long press: mute, zen_mode,
# launch_peep_protection, launch_voice_note, launch_voice_assistant, none).
# The stock APK has no real translation for any of them.
LABELS = {
    'gesture_shortcut_ai_key_title': 'AI键',
    'gesture_shortcut_ai_key_option1': '短按',
    'gesture_shortcut_ai_key_option1_function_1': '超级小爱记忆',
    'gesture_shortcut_ai_key_option1_function_2': '小爱同学',
    'gesture_shortcut_ai_key_option2': '长按',
    'gesture_shortcut_ai_key_option2_function_1': '静音',
    'gesture_shortcut_ai_key_option2_function_2': '勿扰模式',
    'gesture_shortcut_ai_key_option2_function_3': '窥屏防护',
    'gesture_shortcut_ai_key_option2_function_4': '语音笔记',
    'gesture_shortcut_ai_key_option2_function_5': '超级小爱',
    'gesture_shortcut_ai_key_option2_function_7': 'Google 搜索',
    'gesture_shortcut_ai_key_option2_function_8': '实时字幕',
    'gesture_shortcut_ai_key_function_none': '无操作',
}


def _xml(labels):
    lines = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>']
    for name in sorted(labels):
        value = labels[name].replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        lines.append(f'    <string name="{name}">{value}</string>')
    lines.append('</resources>')
    return '\n'.join(lines) + '\n'


def _build(name, package, labels, work, what, target):
    try:
        signed = brightness.package_overlay(
            name, package, {'strings.xml': _xml(labels)}, work,
            priority=PRIORITY, what=what, target=target)
    except SourceError:
        raise
    except Exception as e:
        raise SourceError(f'构建 AI 键中文 overlay 失败：{e}')
    with open(signed, 'rb') as f:
        return f.read()


def build(work):
    """Signed static overlay APK (bytes) for the SecurityCoreAdd AI-key page strings."""
    return _build(NAME, PACKAGE, LABELS, work, 'AI 键中文 overlay', TARGET)


def build_settings(work):
    """Signed static overlay APK (bytes) for the Settings app's AI-key menu row label."""
    return _build(SETTINGS_NAME, SETTINGS_PACKAGE, SETTINGS_LABELS, work,
                  '设置 AI 键入口中文 overlay', SETTINGS_TARGET)
