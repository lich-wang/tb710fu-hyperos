"""TB710FU 刷机工具包（Windows / macOS 通用）入口：flash-windows.cmd / flash-mac.command 用包里的 Python 运行它。

分层（两个平台界面、流程完全一样）：
  platform_layer.py  平台中间层：Windows / macOS 的全部差异（运行时路径、终端、逐键读取、9008 驱动）
  device.py          平板状态与进 9008：adb 认型号、adb reboot edl、pyusb 看 9008（两平台同一套）
  tui.py             文字界面：ANSI 绘制、菜单、提示框
  app.py             流程：菜单项、只核对型号、运行 tool/tools/tb710fu.py
"""
import sys

from app import main

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('\n退出')
        sys.exit(130)
