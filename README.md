# TB710FU 免解锁刷小米澎湃 OS 4

在 **不解锁 Bootloader** 的联想小新 Pad Pro GT（TB710FU，骁龙 8 Gen 3 / SM8650）上，
用官方来源构建并刷入 **小米澎湃 OS 4（HyperOS 4，Android 17，框架来自小米平板 8 yupei）**。

> 本项目的逆向分析、代码和文档主要由 AI 编程助手在作者的指导下完成；
> 作者负责设备操作、方案决策和每一步的实机验证。

> ⚠️ **风险提示**：本项目涉及 9008（EDL）线刷和启动镜像替换，操作失误可能导致设备无法开机、
> 数据丢失或失去保修。设备唯一数据分区（`persist`、`modemst1/2`、`fsg`、`fsc`、`devinfo`、`frp`、
> `keystore`、`ssd`、`secdata`、`uefivarstore`、`cdt`、`ddr`）**任何时候都不要写**，动手前先完整备份。
> 一切后果自负。

## 状态：多台平板真机跑通，欢迎继续测试

除了作者的参考平板，已经有多位测试者在自己的平板上两阶段刷入成功（BL 锁着、`verifiedbootstate=green`、dm-verity 开）：

| 原厂版本 | 报告 | 电脑 |
|---|---|---|
| ZUXOS 1.5.04.495 | 参考平板、#84、#127、#138、#142、#145 | macOS、Windows（原生 Python / 刷机工具包） |
| ZUXOS 1.5.04.470 | #117（另做过一次不清数据升级） | Linux（CachyOS） |
| ZUXOS 1.5.04.519 | #86 | Ubuntu 24.04 |
| ZUXOS 2.5.02.089（Android 17） | #128 的报告者（#130 之后）、#172 | Windows 刷机工具包 |
| ZUXOS 2.5.10.114（Android 17） | #168（本地加了 abl 指纹，#165 之后不用） | Windows 刷机工具包 |

参考平板另外跑通了：`flash --stage upgrade` 不清数据升级；装了 ArmadaOS Freedom 后用 `flash --stage system` 升级，Freedom 不受影响；`restore-stock` 刷回联想原厂。
`restore`（写回自己的备份）也有了真机记录（#10，原厂 2.5.02.089）：写回后要清一次数据才能开机。已知问题和功能清单见 #11。
别的原厂版本、别的电脑还欢迎继续测，步骤见 **[docs/testing.md](docs/testing.md)**，
结果用 [刷机报告](https://github.com/lich-wang/tb710fu-hyperos/issues/new?template=flash-report.yml) 提交（成功、失败、只跑到 `check` 都有用）。

电脑：macOS、Linux；Windows 用下面的刷机工具包。

**发版节奏**：刷机工具包每周发一版，每版都基于当时最新的小米平板 8（yupei）国行官方版本。小米发了新版，本项目会先适配、在参考平板上真机验证，再发版。所以请用 [Releases](https://github.com/lich-wang/tb710fu-hyperos/releases) 里最新的工具包，配合下面「下载」一节里推荐的小米版本。

> **不想自己装环境**：用 Windows / macOS 刷机工具包（[Releases](https://github.com/lich-wang/tb710fu-hyperos/releases) 下载，说明见 [kit/README.md](kit/README.md)）。
> 解压后双击启动脚本，文字界面里按菜单：环境检查自动下载全部依赖 → 自动下载小米官方包 → 备份 → 本机构建 → 进 9008 刷入
> （安卓里打开 USB 调试即可自动进 9008）。真正干活的仍是本仓库的 `tools/tb710fu.py`，检查和确认步骤一样。

> **推荐用 AI Agent 来做**：让一个能执行命令的 AI 编程 Agent 先读 [`AGENT.md`](AGENT.md)。
> 它只用仓库里的脚本，遇到问题不刷机，整理好报告给你看过后用 `gh` 提 issue；进 9008、写入前的确认都由你来做。

开机向导里**不要登录小米账号、不要打开查找设备**（查找设备依赖小米 TEE，见下面“未完成”表）。

## 功能与修复

### 系统：已完成（都已真机验证）

| 功能 / 修复 | 说明 | PR |
|---|---|---|
| 锁 BL 启动小米框架 | 联想原厂内核 / vendor + 小米 yupei system / system_ext / product，testkey 重签，green、dm-verity 开 | #22 #23 #24 #25 |
| 小米 OS4.0.14.0.XPZCNXM | 推荐底包（OS4.0.12.0、OS4.0.5.0 也支持） | #65 #205 |
| 刷新率 60 / 120 Hz | 恢复 `ro.vendor.fps.switch.default`，设置里可切换；90 Hz 照联想原厂不提供（屏幕 90 Hz 下感应不到笔） | #100 #160 |
| 刷新率 144 Hz | `fpsList` 加 144 + 小米 displayfeature HAL（独立 SELinux 域） | #101 |
| 自动亮度 | 从联想原厂 product 取亮度映射，缩放到 MIUI 1–4095，不再每秒只变 1 级 | #136 |
| 护眼模式 | 小米护眼滑块同步到 AOSP 夜间显示（4082K–2596K） | #123 |
| 色彩风格 / 色温 | 生动 / 专业原色经小米 displayfeature HAL 生效；暖色 / 冷色（6000K / 7000K）和色盘自定义颜色由 miui-services 补丁走 AOSP 白点矩阵；“智能色温调节”未处理 | #101 #139 #220 |
| 小米相机前摄 | 补小米相机角色表（联想相机 HAL 没有小米的 tag） | #51 |
| 小米相机后摄拍照 | 全尺寸 JPEG、不再每张卡 12 秒、不偏色；单摄人像 | #93 |
| 小米相机微距 | 顶部菜单的“微距模式”打开第二颗后摄（2MP 定焦微距，拍照 1600×1200、录像 720p） | #169 |
| 小米相机美颜 / 人像美颜入口（仅修复闪退） | 联想 HAL 不发布小米美颜版本 tag，应用回退到已不受支持的旧类型 `"1"`，点美颜就抛 `unknown beauty type`。补丁让缺失的版本回退为现代版本 3、旧类型映射为 `"2"`、面板跳过不支持的类型；真机拍照与人像里都能打开美颜面板，滑杆值进入 `updateBeauty`。**成片无美颜效果**（2026-12-27 实测）：小米美颜算法在 vendor HAL，联想 HAL 不认 `xiaomi.beauty.*` 等 tag | #213 |
| 手写笔 | Lenovo Tab Pen Plus 蓝牙 HID 连接和四种笔键操作 | #92 |
| 磁吸皮套 | 合上休眠、打开点亮（`hall_irq` 按键映射） | #55 |
| 双击亮屏 | 走 vendor 的 ITouchFeature；关掉不可用的人脸入口（不再闪退） | #129 |
| 查找设备不再卡死 | vendor 加空的 IMTService，查找设备主页能进出、小米云服务同步正常 | #103 |
| 小米账号登录 | 保留查找设备组件（只为账号能登录）；框架不加 `.DEV`、mi_ext 属性按 TB710FU 改 | #63 #125 |
| 关掉系统自带更新 | 去掉 `app/Updater`，避免装上小米平板 8 Pro 的 OTA | #53 |
| 人脸解锁 | 小米软件人脸（`com.miui.face`，不走 TEE），取自红米平板 Pro 官方包；`framework` 自动下载（按段约 45 MB，不行再用本项目 Release），按 sha256 核对；联想 2.5.02.089 的 vendor 自带人脸特性声明（会让设置走用不了的高通人脸），构建时去掉 | #126 #157 |
| 右侧侧滑返回 | 右边缘触摸坐标头几帧卡在最大值，小米输入分发误判成竖直滑动交给应用；`libmiinputflinger` 竖直判定加 20 px 下限 | #141 |
| WPS Office PC | 移植小米 PC 引擎（chroot Linux 用户空间 + 服务 + SELinux 策略）到 vendor，取自同一个小米包（vendor 多约 480 MB）；首次打开要等几分钟拷贝程序镜像；联想 2.5.02.089 的 vendor 上替换联想自己 PC 引擎的 `/dev/shm` 标签 | #137 #158 |
| 144 Hz 下手写笔 | 屏幕硬件只在 60 / 120 Hz 感应主动笔：照联想原厂在笔靠近或落笔时临时切到 120 Hz，停笔 10 秒恢复。90 Hz 下屏幕完全感应不到笔，照联想原厂从设置里去掉（升级前选了 90 Hz 的，打开一次设置里的屏幕刷新率页面就会改成 144 Hz） | #161 |
| 原装键盘麦克风静音键与指示灯 | 按小米 `Generic.kl` 生成联想键盘按键映射（`KEYCODE_MUTE`）；照联想原厂打开系统的麦克风开关，按下切换麦克风隐私开关并提示；麦克风隐私状态经原厂 Lenovo HAL 同步到键盘的麦克风静音指示灯（`setKeyboardStatus(3, …)`）。音量一键静音状态也经同一个 HAL 同步到音量静音指示灯（`setKeyboardStatus(2, …)`，静音亮、取消静音灭）。`OS4.0.12.0.XPZCNXM` 的原装 IIC `17ef:6271` 键盘上，麦克风侧（实体键、快捷开关与 Toast）和音量侧（实体键两个方向）均已真机验证 | #170 #185 #195 |
| 原装键盘分屏键 | keylayout 把 HID `0x0c0395` 映射为 `WINDOW`（171）；`miui-services.jar` 的 `KeyboardCombinationManagerStubImpl.interceptKey` 直接识别并触发原生 `launch_split_screen_to_left`。真机验证实体分屏键进入分屏，键盘源 `WINDOW` 注入在米家、小米社区主页也通过 | #188 |
| 原装键盘放大窗口键 | keylayout 把 HID `0x0c0394` 映射为 `FULLSCREEN`（`KEYCODE_FULLSCREEN` = 325）；`miui-services.jar` 的 `KeyboardCombinationManagerStubImpl.interceptKey` 让单键直接触发原生 `launch_app_full_window`（与 Meta+上方向键同一条），把自由窗口/分屏放大回全屏。已真机验证实体键 `keyCode:325`（deviceId 9）→ `shortcut:0+325 ... result:true`，ADB 注入也通过 | #188 |
| 原装键盘 AI 键 | keylayout 把 HID `0x0c0398` 映射为 `MI_AI`（`KEYCODE_MI_AI` = 690），并打开 `input_shortcut_support_ai_key`；小米原生 `MiAiKeyRule` 处理：单击默认小爱记忆，长按默认语音笔记。真机验证实体键 `keyCode:690`，用户确认正常；首次使用需在平板上完成引导/授权 | #194 |
| 我的设备 / 关于本机 | 机型名用联想原厂的“联想小新平板Pro GT”；处理器、电池、摄像头、屏幕尺寸、分辨率由 HTMLViewer 直接回答联想的规格（中 / 英），不再去小米服务器查小米平板 8 的。升级上来的平板，旧缓存最多 8 小时后换成联想的 | #192 |
| 可选精简、Chrome / Edge 替换浏览器（默认不做） | 工具包菜单 `s` / `framework --debloat`：按组删小爱、统计上报与系统广告、儿童空间与家人守护、第三方推广应用、小米商城等（搜狗、百度输入法保留）；`--edge-apk` 或 `--chrome-apk` 使用用户提供的完整安装包，核对签名后替换小米浏览器。Chrome 支持完整 APK / 平铺分包 APKS；OS4.0.14.0 上已验证四分包清数据首启复制到 `/data/app/`、设为默认浏览器及网页访问。升级后旧浏览器可能留下；详见 `docs/porting.md`「可选精简」 | #263、#287 |

### 刷机工具：已完成

| 功能 / 修复 | 说明 | PR |
|---|---|---|
| 检查与备份 | `check` 认 testkey ABL（495 / 470 / 519 / OTA 前旧版 / 2.5.02.089 / 2.5.10.114 / ROW 18.5.10.114）、`backup` 完整 9008 备份、`pull` 按当前槽取联想组件 | #18 #19 #44 #91 #96 #124 #130 #165 |
| 原厂 495 系 ABL | 刷机时换仓库自带的 CN 279 abl，不用下载联想包 | #39 #71 |
| 构建 | `import` / `vendor` / `framework` / `bootchain` / `package`，跨平台可复现 | #20–#25 #28 #67 #107 |
| 两阶段刷入 | `flash` 第一阶段（不带查找设备）→ 过开机向导 → 第二阶段；每次写入读回 | #29 |
| 不清数据升级 | `flash --stage upgrade` | #52 |
| 换了电脑 / 工作区后升级 | `flash --stage adopt`：只读核对平板跑的是本项目刷的系统（279 abl、测试密钥签名、system 的 dm-verity 根哈希、验证过的小米版本），补一份刷入记录，之后照常 `upgrade` | #201 |
| 装了 Freedom 后升级安卓 | `flash --stage system`：只写 super + 重签 vbmeta / vbmeta_system，kShimC 和 Freedom 不动 | #61 #63 #99 |
| 恢复 | `restore` 写回自己的备份；`restore-stock` 恢复联想官方原厂 495 | #29 #40 #59 #95 |
| 9008 稳定性 | edl 固定版本、写入等 60 秒确认、按扇区读分区、自带 9008 加载器 | #73 #81 #83 #91 |
| 环境检查与报告 | `doctor`、`report`、刷机报告模板、测试指南、Agent 规程 | #31 #33 |
| Windows / macOS 刷机工具包 | 文字界面、自带依赖、自动下载、本机构建、进 9008 刷入 | #105 #109 #111 #114 #121 #133 #144 #159 |

### 未完成 / 已知限制

| 项目 | 状态 | Issue |
|---|---|---|
| 查找设备开关 | 已知限制：`uDevId` 来自小米 TEE（MiTEE），开关打不开 | #89 |
| 小爱同学语音唤醒 | 已知限制：唤醒模型能加载，但开始识别时联想音频校准（ACDB）里没有这条自定义语音通路的校准数据；换小米的校准会影响录音、通话、扬声器。自定义唤醒词另缺小米 MiSoundModel HAL | #140 |
| 快充图标 | 已知限制：缺小米 micharge HAL | #138 |
| 妙享桌面连锁屏的手机 | 已知限制：手机锁屏时输了密码也进不去手机桌面（缺小米 mrm HAL，依赖小米 TEE）；手机解锁状态下正常 | #174 |
| 音质音效 / 杜比全景声 | 部分完成：「音质音效 → 音效选择」可在杜比全景声和小米音效之间切换，杜比开关、均衡器预设不再崩溃（#209）；杜比参数和联想原厂一致，大音量破音在 #212 跟进；控制中心的杜比开关磁贴还没有（#227） | #173 #209 |
| 超级小爱专家模式、小米支付 | 已知限制：依赖小米 TEE / 安全芯片 | — |
| 小米云备份 | 已知限制：云备份准备阶段要取设备安全 ID（FID），联想 vendor 没有小米 TEE，FID 为空，备份显示“服务连接中断”。和查找设备同源 | #237 #89 |
| 小米“手写笔”设置页 | 已知限制：只认小米笔（联想笔按键已映射） | — |
| 联想 Tab Pen Pro 书写震感 | 第一版待测试：照联想原厂经蓝牙打开笔的书写震感（所有应用都震，一笔连续写超过 10 秒的部分不震；`adb shell settings put global pen_haptic_feedback 0` 关闭，`pen_haptic_level` 0–5 调强度）。作者没有 Pro 笔，请有笔的朋友反馈 | #247 |
| 小米相机美颜效果 / 后摄测光 / 白平衡 | 已知限制：点美颜、人像美颜不再闪退，但成片没有美颜效果（缺小米 vendor HAL 的美颜算法与 tag）；后摄测光过激、默认偏暗、白平衡属于联想 CamX 的 3A 调校差异。APK 补丁不解决这些 | #213 |

功能逐项的真机记录在 #11。

## 原理一览

```
ABL（未解锁，信任 AOSP testkey）
 ├─ boot / init_boot / dtbo / vendor_boot = 联想原厂组件（vendor_boot 的 fstab 补 EROFS 条目），按设备的回滚索引用 testkey 重签
 ├─ vbmeta / vbmeta_system = testkey 重新签名，链到各分区的 verity
 └─ super = 小米 yupei 官方 system / system_ext / product  +  联想原厂 vendor / odm / *_dlkm
```

- **为什么锁 BL 也能刷**：这台机器的 ABL 信任 AOSP 公开测试密钥（`testkey_rsa4096`）。`check` 会确认你的平板是不是这样。
  详见 [docs/boot-chain.md](docs/boot-chain.md)。
- **联想 vendor 跑小米框架需要补什么**：兼容性检查、差异清单、小米 HAL，见 [docs/porting.md](docs/porting.md)。
- **全用官方来源**：联想组件从你自己的平板备份读（或联想官方 9008 包），小米组件来自小米官方 OTA；
  刷机包在你自己的电脑上构建，只属于你这台平板（绑定芯片序列号、当前槽、回滚索引）。仓库不分发系统镜像（只带了两个联想的小文件：9008 加载器和原厂 495 平板要换用的 CN 279 abl，见 [tools/THIRD_PARTY.md](tools/THIRD_PARTY.md)）。

## 下载

本仓库只有脚本和少量必需的文件；系统镜像要你自己从官方下载。

| 要下载的 | 什么时候要 | 地址 | 大小 / 校验 |
|---|---|---|---|
| 小米平板 8（yupei）官方全量 OTA **OS4.0.14.0.XPZCNXM**（推荐） | 必需 | `https://bkt-sgp-miui-ota-update-alisgp.oss-ap-southeast-1.aliyuncs.com/OS4.0.14.0.XPZCNXM/yupei-ota_full-OS4.0.14.0.XPZCNXM-user-17.0-34a8920110.zip` | 10049411888 字节；md5 前 10 位 `34a8920110` |
| 小米 yupei 官方全量 OTA OS4.0.12.0.XPZCNXM | 可选（旧版本） | `https://bkt-sgp-miui-ota-update-alisgp.oss-ap-southeast-1.aliyuncs.com/OS4.0.12.0.XPZCNXM/yupei-ota_full-OS4.0.12.0.XPZCNXM-user-17.0-e8fb5f8e57.zip` | 10049353444 字节；md5 前 10 位 `e8fb5f8e57` |
| 小米 yupei 官方全量 OTA OS4.0.5.0.XPZCNXM | 可选（旧版本） | `https://bkt-sgp-miui-ota-update-alisgp.oss-ap-southeast-1.aliyuncs.com/OS4.0.5.0.XPZCNXM/yupei-ota_full-OS4.0.5.0.XPZCNXM-user-17.0-4fe489f542.zip` | 9922261403 字节；md5 前 10 位 `4fe489f542` |
| 联想官方原厂 ZUXOS 1.5.04.495 线刷包 | 只有 `restore-stock`（刷回联想原厂）要 | `https://zsk-cdn.lenovows.com/%E7%9F%A5%E8%AF%86%E5%BA%93/Flash_tool_image/TB710_ZUXOS_1.5.04.495_Tool.7z` | 10156610508 字节；sha256 `d225179fd0f40094085e15402b686d7b2203e9d3ef793c5e264417af7e4e27ae`；**有解压密码，本仓库不提供** |

- 大文件建议 `aria2c --async-dns=false -c -x 16 -s 16 <地址>`（可断点续传）；小米包放到 `work/`，`doctor --verify-downloads` 会核对大小和 md5。
- 不用另外下载：9008 加载器、原厂 495 平板要换的 CN 279 abl、AOSP 工具和测试密钥都在仓库里（见 [tools/THIRD_PARTY.md](tools/THIRD_PARTY.md)）；
  联想原厂组件从你自己平板的备份读。平板已经刷过别的系统、备份里没有原厂组件时，才要联想国行官方 9008 包（地址见 [docs/boot-chain.md](docs/boot-chain.md)）。

## 文档

| 文档 | 内容 |
|---|---|
| [docs/testing.md](docs/testing.md) | **真机测试指南**：准备、环境检查、构建、刷入、报告 |
| [AGENT.md](AGENT.md) | 给 AI Agent 的规程：只用仓库脚本、遇到问题不刷机、用 `gh` 提 issue |
| [docs/boot-chain.md](docs/boot-chain.md) | 锁 BL 启动原理、AVB/防回滚、备份、启动链、刷机包、刷入与写回、9008、900E |
| [docs/porting.md](docs/porting.md) | 联想原厂 vendor 跑小米框架：兼容性检查、差异清单、小米 HAL、lwky |
| [hyperos/README.md](hyperos/README.md) | 笔键映射、USB 网络共享（NCM）overlay |

## 仓库结构

```
tools/          tb710fu.py + tb/：doctor 环境检查、check 是否信任测试密钥、abl 原厂 495 替换用的 CN 279 abl、backup 9008 完整备份、pull 取联想组件、
                import 导入小米 OTA、vendor / framework 构建、bootchain 启动链与签名、package 刷机包、
                flash / restore 9008 写入与写回、restore-stock 恢复联想官方原厂（restore 用不了时；同样要完整备份）、report 刷机报告信息
                make_super.py、erofs_meta.py（构建用到）、lp_unpack.py、research/（研究脚本）、ci/、mac/displaymode.swift
kit/            Windows / macOS 刷机工具包（文字界面、环境检查与下载、构建、进 9008；toolchain/ 是依赖的构建和发布脚本）
hyperos/        笔按键映射、NCM overlay 源码
extras/         Mac 无线副屏色彩测量与描述文件
docs/           文档
AGENT.md        给 AI Agent 的规程
work/           （不入库）你自己设备的备份、底包、构建产物
```

## 相关项目

- 想在这台平板上跑 Linux / Steam：见 [ArmadaOS Freedom](https://github.com/ArmadaOS-Freedom/armadaos-freedom)。
- 本仓库前身 [tb710fu-hyperos-steamos](https://github.com/lich-wang/tb710fu-hyperos-steamos)（HyperOS 4 + SteamOS 双系统，已归档）。

## 许可

GPL-2.0，见 [LICENSE](LICENSE)。本仓库不含小米、联想或高通的系统镜像；只原样带了两个联想的二进制：9008 加载器 `firmware/lenovo-zuxos-495/xbl_s_devprg_ns.melf` 和 CN 17.0.04.279 的 `firmware/lenovo-cn-279/abl.elf`（不在 GPL 范围内，见 [tools/THIRD_PARTY.md](tools/THIRD_PARTY.md)）。
