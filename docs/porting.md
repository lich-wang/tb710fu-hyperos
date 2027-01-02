# 联想原厂 vendor 跑小米框架：需要补什么（#5 研究结论）

> 2026-11-11。比较对象：
> - **联想原厂**：CN ZUI 17.5.04.414 官方 9008 包里的 vendor、odm、vendor_dlkm、system_dlkm，用 `tb710fu.py pull --package` 取出；
> - **移植包**：酷安 HyperOS 3.0.305 移植包的 vendor、odm、dlkm，也就是现在 HyperOS 4 方案里用的那份；
> - **yupei**：小米平板 8 `OS4.0.5.0.XPZCNXM` 官方包里的 system、system_ext、product、mi_ext、vendor、odm，用 `tb710fu.py import` 取出。
>
> 方法：在 Linux 上只读挂载，用 `tools/research/` 里的脚本比较（用法见各脚本开头）。下面凡是没在真机上验证过的，都标明了"推测"或"待真机"。

## 结论

1. **联想原厂 vendor 和小米 Android 17 框架在离线检查上是兼容的**：
   - VINTF：原厂 vendor 的 target-level 是 8，它的 29 个 `android.*` HAL 版本都在框架 FCM 8 的允许范围内；
   - SELinux：原厂 vendor 的策略和 yupei 框架的策略直接编译通过，**不需要** `hyperos/sepolicy_compat.cil`；
   - VNDK：vendor API 是 34，SELinux 版本 34.0；yupei 框架带有 `com.android.vndk.v34.apex` 和 `mapping/34.0.cil`；
   - 例外：小米 system 的 `media.settings.xml=/vendor/etc/media_profiles_vendor.xml` 指向的文件，联想原厂 vendor 里没有（只有 `media_profiles.xml` 等），zygote 会因此 abort，所以这一行仍然要注掉（#7）。
2. **移植包的 vendor 就是联想原厂 vendor**，底子是 1.5.04.428：
   - 3645 个文件里有 3566 个和 414 原厂逐字节相同，原厂的文件一个没少；
   - 改动只有几十个文件（见下面"差异清单"）。
3. 移植包里的小米 HAL 二进制**来源不明**：
   - 它们和 yupei 的不同，版本和接口倒是一样；
   - vendor 被改成了 `Xiaomi/mivendor_pad8650_cn … OS3.0.301.0.WOYCNXM`，odm 来自 piano（`OS3.0.305.0.WPWCNXM`）。
   - 按"只用官方来源"的原则，**不用它们**。
4. 如果需要小米 HAL，可以从 yupei 官方 vendor 取，依赖库都找得到。但其中 4 个服务用到了比 VNDK v34 更新的 libc++ 符号，要连同 yupei 的 `libc++.so` 一起改名带上（见"小米 HAL"一节）。**先做一个不带任何小米 HAL 的构建，上真机看缺了什么，再按需加**。

## 兼容性检查（离线）

| 检查 | 结果 | 怎么查 |
|---|---|---|
| vendor target-level | 8（`vendor/etc/vintf/manifest_pineapple.xml`，SM8650 的 SKU） | `vintf_check.py mnt len_ xm_ pineapple`，第 1 项 |
| 框架支持的 FCM | 7、8、202404、202504、202604 | 同一条命令，第 1 项（`xm_system/system/etc/vintf/compatibility_matrix.*.xml`） |
| 原厂 vendor 的 `android.*` HAL 版本是否被 FCM 8 接受 | 29/29 | 同一条命令，第 2 项 |
| 原厂 vendor 的设备兼容性矩阵要求的框架服务 | 缺 HIDL 的 `android.frameworks.sensorservice@1.0`、`android.hidl.memory`（Android 17 已去掉 HIDL 版本）；开机时 libvintf 也会做这项匹配，缺项不影响启动（参考平板真机开机正常） | 同一条命令，第 3 项（`len_vendor/etc/vintf/compatibility_matrix.xml` 对 yupei 的 system / system_ext / product manifest） |
| SELinux：原厂 vendor + yupei 框架 | **编译通过**（不加补丁） | `sepolicy_compile.sh len_` |
| SELinux：移植包 vendor + yupei 框架 | 不加补丁失败（`vendor_sepolicy.cil:18860`），加 `sepolicy_compat.cil` 才通过，和平板现状一致，可以作为对照 | `sepolicy_compile.sh port_ …` |
| VNDK v34 | yupei `system_ext/apex/com.android.vndk.v34.apex` | — |
| media_profiles | 原厂有 `media_profiles.xml`、`media_profiles_pineapple.xml` 等，但**没有** system 指定的 `media_profiles_vendor.xml` | — |

Ubuntu 的 secilc 3.9 不认识 Android 17 新加的 `(policycap functionfs_seclabel)`，编译前要先去掉这一行，脚本里已经处理了。

## 差异清单（移植包 vs 联想原厂）

`vendor_diff.py` 按内容逐个比对：

| | vendor | odm |
|---|---|---|
| 和原厂相同 | 3566 | 10 |
| 路径相同、内容不同 | 43 | 1（build.prop） |
| 只有移植包有 | 33 | 25 |
| 和 yupei 相同 | 3 | 11 |

"路径相同、内容不同"的 43 个文件里，相机库、IMS、firmware、`audio.primary` 这类多半是 428 和 414 的版本差，不是作者改的（推测）。确定是作者改的有：

| 文件 | 改动 | 处理 |
|---|---|---|
| `etc/fstab.qcom` | 每个逻辑分区加一条 erofs；system、vendor 等去掉了 `avb=` | **要做**：加 erofs 条目。`avb=` 保留，因为我们会用 testkey 给 vbmeta_system 和新镜像重签（#8），不需要关校验。vendor_boot 里的第一阶段 fstab 也要同样改（#8） |
| `build.prop` | vendor 身份改成 `Xiaomi/mivendor_pad8650_cn` | **不改**：vendor 保持联想身份，小米机型身份放在 product 的 build.prop（#7）。小米框架是否读 `ro.product.vendor.*` 待真机 |
| `etc/init/init.spdaemon.rc`、`bin/init.qcom.post_boot.sh` | `ro.product.device`、`ro.product.name` 改成读 `lwky.hyper.*` | **不要**。原厂系统上这两个属性的值就是 `TB710FU`：`post_boot.sh` 比较的是 msmnile/kona/msm8952 等别的平台名，`init.spdaemon.rc` 判断的是 `ro.product.device=pineapple`，原厂本来就都不匹配。换成小米的机型名，结果和原厂一样。作者的改动反而让 spdaemon 那段在原厂不执行的情况下执行了 |
| `etc/init/vendor.lenovo.hardware.keyboard.rc` | 多出一行 `eabled`（拼写错误，init 会报错跳过） | 不要 |
| `etc/selinux/*` | 合并了小米 mivendor 的整套策略（`vendor_sepolicy.cil` 里和小米相关的规则，原厂 54 行，移植包 1197 行） | **不要整套**。只给真正加进来的小米 HAL 写最小策略（类型、`service_contexts`、`file_contexts`、必要的 allow） |
| `etc/selinux/vendor_mac_permissions.xml` | 换成 yupei 的 | 不要（推测只和小米 vendor 应用的签名有关，待真机） |
| odm `etc/build.prop` | 加了小米的媒体、视频、显示属性（`debug.config.media.video.*`、`persist.vendor.audio.effectimplenter=dolby` 等） | 先不要；真机上相机、视频功能不对时再逐条加 |

## 小米 HAL

移植包加进来的，以及 yupei 里的对应版本：

| HAL | 移植包 | yupei | 作用 | 处理 |
|---|---|---|---|---|
| `vendor.xiaomi.hardware.displayfeature_aidl` V2（+ `bin/displayfeature`、`libdisplayfeature*`、`libtflite` 等） | 有 | V2 | 小米"色彩风格"、阅读模式等，`DisplayFeatureManagerService` 用它 | #101 已加（144 Hz）；色彩风格经 MI-SF 生效；色温由 miui-services 补丁走 AOSP 矩阵（#139） |
| `vendor.xiaomi.hardware.misys.core` V1、`misys.common` V3 | 有 | 有 | 小米系统服务的文件操作通道（推测：备份、主题等会用） | 先不加，待真机 |
| `vendor.xiaomi.hardware.micharge` V2 | 有（被 `init.lwky.rc` 的 `micharge-hal_lwky` 启动） | V2 | 电池、充电信息和小米"智能充电" | 先不加，待真机 |
| `xiaomi.system.hypsys`（`bin/hypsys_vendor`）+ `blackbox` | 有 | 有 | 系统诊断、日志 | 不要（推测非必需） |
| odm：`mlipay`、`mfidoca`、`vsimapp`、`aidl.tidaservice`、`aidl.mtdservice` | 有 | 有 | 小米支付、FIDO、虚拟 SIM、设备身份；都依赖小米 TEE 里的 TA，联想固件上没有 | **不要**：放进来也用不了。查找设备只需要有一个 `IMTService`：vendor 步骤加一个空服务（#89，见下面 #6） |
| odm：`mslgservice` + `assets/rootfs-25.09.04.tgz` + `start-rootfs.sh` 等 | 有 | 有（rootfs-26.04.02） | 小米 PC 引擎：chroot 跑的 Linux 用户空间，WPS Office PC、CAJ、CAD 的 Linux 版靠它（应用在 `mslg_app` 域，经远程桌面画到安卓窗口） | **#137 已加**：`tools/tb/mslg.py` 从 yupei odm 取 `mslgservice`、7 个脚本、rc、`mslgusrimg`、rootfs tgz（按 sha256 核对），装到 vendor（`/vendor/bin`、`/vendor/etc/mslg`，路径 `/odm/`→`/vendor/`）；`mslgservice` 的 libc++ 依赖改成 displayfeature 带的 `libcxx.so`（缺 `basic_filebuf`）；yupei vendor 策略里提到 mslg 的语句（`_202404`→本机版本，删 neverallow 和只给 neverallow 用的 `base_typeattr_*`）+ 同一段里 7 条不带 mslg 字样的（内核读 usr 镜像、init 往 rootfs 挂共享存储等）；文件上下文含 `/dev/shm`→`shmfs`、属性上下文 6 项、`ro.vendor.mslg.rootfs.version`。和 yupei 整套编译后的策略逐条比对过：`mslgd`/`mslg_app` 只差小米独有类型。不需要小米内核驱动（chroot、losetup、tar 用联想 toybox）。参考平板真机打开 WPS Office PC（首次打开要等它把 1.2 GB 的程序镜像拷进 `/data/vendor/rootfs`，期间是透明界面、点不动） |
| `lib_bt_lhdc.so`、`lib_misound_asc.so`、`libEseUtils.so`、`libesesbprovision.so` | 有 | — | 蓝牙 LHDC、小米音效、eSE | 不要（推测非必需） |

### 从 yupei 取 HAL 的可行性（`hal_deps.py`）

- **库依赖**：yupei 的 `displayfeature_aidl-service`、`displayfeature`、`micharge-service`、`misys.core-service`、`hypsys_vendor`，在"联想 vendor + VNDK v34 + LLNDK"下都能找到，缺的只是 yupei 自己的几个接口库（`vendor.xiaomi.hardware.*-ndk.so`、`libdisplayfeature*`、`libtflite`、`libmisight` 等），一起带上即可。
- **符号**：yupei 的 vendor 是按 API 202404（Android 15）编译的，比 VNDK v34 的 libc++ 新：
  - `bin/displayfeature`：0 个找不到的符号；
  - `displayfeature_aidl-service`、`misys.core-service` 缺 `std::__1::__libcpp_verbose_abort`；
  - `micharge-service`、`hypsys_vendor` 还缺 `basic_filebuf::open` 等 5–8 个符号。
  - 原样放进去，这几个服务会在动态链接时失败（推测，待真机）。
- **办法**：yupei 的 vendor 自带一份 `libc++.so`（有这些符号）。把它改名一起带上：用等长字符串改 SONAME，例如 `libc++.so` → `libcxx.so`，并改那几个二进制的 NEEDED。只改动态段里的库名，不动代码。改过的二进制在构建清单里标明原始 sha256 和改动。

## 移植作者的系统改动（lwky）

来自现在平板上的 system（`init.lwky.rc` + `system/lwky/`）：

| 内容 | 作用 | 处理 |
|---|---|---|
| `set_res.sh`（`cmd window size 2000x3198`） | 把分辨率改成 2000×3198 | **去掉**（已知原生 3200×2000 没问题） |
| `wmhp.sh` + `wmhp/*.xml` | 把窗口规则（平行视界、固定方向、自动 UI 列表）写进 `/data/system/cloudFeature_*` 并 `chattr +i` 锁住 | 先去掉；平板应用显示有问题时，再用自己的 overlay 或数据文件实现，不锁文件 |
| `lwky_smart_charge_hyper` | 按电量和屏幕状态写 `/sys/class/power_supply/battery/charge_control_limit` 和 `charging_enable` | **去掉**。这多半就是之前 Linux 下看到的"只充到 80%"（推测）。充电上限以后用小米的 micharge 或设置项来做 |
| `lwky_cover` | 静态链接的小程序，读 `hall_irq` 和 `persist.sys.device_case_enabled`，按皮套开合控制背光 | 待真机：先看联想 vendor 自己有没有处理皮套。需要的话自己写，不用来历不明的二进制 |
| `on property:*` 那几段 chmod/write（`/proc/gesture_control`、`/proc/support_pen`、`/proc/game_mode`，以及 `/sys/class/xm_power/*`） | 把小米设置项（双击唤醒、手写笔、高触控采样率）接到联想内核的节点上 | **去掉**：联想 vendor 策略不让 init 改 `/proc` 下的文件（`chown`/`chmod`/`write` 全被拒，#119），这段从来没生效过；双击唤醒改由 vendor 的 ITouchFeature 服务（见 #6）；`xm_power` 在联想内核上不存在 |
| `start micharge-hal_lwky` | 启动 micharge HAL | 跟着 micharge 的决定走 |
| `lwky.hyper.*` 属性 | 机型伪装，供 vendor 脚本读取 | 不要（vendor 那边改成写死，见上） |

product 侧的其他改动（`pagesize.max`、`lcd_density`、device_features、手写笔、电池属性、mi_ext 合并、查找设备、人脸）由 `tb710fu.py framework` 处理，见下面 #7。

联想原装键盘的两份 keylayout（`Vendor_17ef_Product_6271.kl`，IIC `17ef:6271`；`Vendor_17ef_Product_187f.kl`，USB `17ef:187f`）也由 `framework` 生成：取**本版本自己的** `system/usr/keylayout/Generic.kl`，末尾加一行 `key usage 0x0c0391 MUTE`（联想原装键盘的麦克风静音键，原厂 ZUXOS 1.5.04.495 的 `Vendor_17ef_Product_6271.kl` 里就是同名映射；原厂文件另有一批联想扩展键名 `KEYBOARD_RESTORE`、`LENOVO_VOLUME_MUTE` 等，框架不认，整份复制会让 `KeyLayoutMap` 解析失败、静默退回 `Generic.kl`，所以不放静态副本，#135）。
按下这个键平时由 AOSP 处理：`PhoneWindowManager.interceptKeyBeforeQueueing` 对 `KEYCODE_MUTE` 调 `toggleMicrophoneMuteFromKey()`，切换软件麦克风隐私开关（`SensorPrivacyManager`，和快捷开关 / 隐私设置里的麦克风开关是同一个状态）并弹出框架自带的提示（`mic_access_off_toast` / `mic_access_on_toast`，已本地化）。它先看 `supportsSensorToggle(MICROPHONE)`，即 framework-res 的 `config_supportsMicToggle`：小米平板 8 是 false（按键被静默丢掉），联想原厂（ZUXOS 1.5.04.495）是 true，原厂键盘策略切的也是同一个 `SensorPrivacyManager` 状态。所以 `framework` 照原厂在 `/product/overlay` 加一个只设 `config_supportsMicToggle=true` 的静态 overlay（`TB710FUMicToggleOverlay.apk`，`tools/tb/micmute.py`；打包、签名沿用亮度 overlay 的做法，读回核对；product / system_ext 已有 overlay 也设这个值时停下），services.jar 的键盘静音指示灯桥接见下面两段；状态栏图标仍未做（#171）。

原装 IIC 键盘的麦克风静音指示灯不走 Linux evdev LED：`getevent -lp` 的键盘设备（`17ef:6271`）只上报 `LED_CAPSL`，所以 AOSP `KeyboardLedController` 的标准路径显示 0 个 mic-mute lights；音量静音灯同样是 0 个。MIUI 的 `MuteLightFeature` 只面向小米私有键盘（由 HyperOS cust feature `support_keyboard_mute_light` 控制，当前为 false），不适用于联想键盘。原厂 vendor 的 `vendor.lenovo.hardware.keyboard-service` 一直保留并运行：它的 `IKeyboard/default` Binder 接口有 `setKeyboardStatus(type, state, arg, out)`，vendor SELinux 已把 `system_server` 列入 `hal_lenovokeyboard_client`，无需改动。`tools/tb/keyboardled.py` 给 `system/framework/services.jar` 的 `KeyboardLedController` 加一个原始 Binder 桥：麦克风侧在 `updateMicMuteLedState()` 算出隐私状态后调用 `setMicrophoneMuted()`，经 `type=3, state=1/0` 写 `keyboard_status=3/4`（静音亮／取消静音灭）；音量侧在 `updateVolumeMuteLedState()` 算出静音状态后调用 `setVolumeMuted()`，经 `type=2, state=1/0` 写 `1/2`（静音亮／取消静音灭）。两处原有 AOSP 标准 LED 处理均保留。它在 `penrate.py` 和 `audiorotation.py` 对同一个 jar 的补丁之后应用，只改 `classes2.dex`，同时移除旧 `services.*` 的 OAT/ART/fs-verity 派生文件。

音量灯还需要修正 AOSP 的广播入口：`KeyboardLedController` 的 `STREAM_MUTE_CHANGED_ACTION` 接收器只在 `EXTRA_VOLUME_STREAM_TYPE == USE_DEFAULT_STREAM_TYPE` 时刷新，而 AudioService 实际发的是 `STREAM_MUSIC=3`，所以从不触发；`updateVolumeMuteLedState()` 原先查询活动流哨兵，切换活动流后也可能保留旧灯态。补丁让接收器只接受 `STREAM_MUSIC`，并让该查询显式使用 `STREAM_MUSIC=3`。`systemRunning()` 只把原有的 `what=2`（麦克风）和 `what=3`（音量）消息投递到 `mHandler`，不在 system_server 主线程同步调用 HAL；`onInputDeviceChanged()` 已运行在该 handler 上，直接同步两盏灯。已真机验证：保留数据升级后，实体麦克风键仍写 `3/4`；音量键静音/取消静音的广播分别触发 HAL 写 `keyboard_status=1/2`，用户确认音量静音灯两个方向正常（#171、#195）。

分屏键（HID `0x0c0395`）在 keylayout 里映射为 `WINDOW`（`KEYCODE_WINDOW` = 171）。单按 WINDOW 在本版 HyperOS 没有处理，键盘快捷方式表也走不通：`KeyboardCombinationManagerStubImpl.interceptKey()` 对 `metaState == 0` 的 down 会在匹配规则前直接返回 false。因此 `framework` 在 `system_ext` 的 `miui-services.jar` 里补了 `KeyboardCombinationManagerStubImpl.interceptKey`（`tools/tb/miuiservices.py`）：识别 171 后，在首次 ACTION_DOWN 调 `ShortCutActionsUtils.triggerFunction("launch_split_screen_to_left", "0+171", Bundle(), false)`，与 Meta+左方向键最终走同一个原生分屏动作（`type=11`）。默认向左分屏（原厂分屏键没有方向）。补丁对 DOWN/UP 都返回 true，不过实测上层仍会把 WINDOW 事件转发给前台应用；米家、小米社区没有可见副作用，同时分屏正常触发。真机验证：实体分屏键和键盘源 `WINDOW` 注入均在米家进入分屏，小米社区主页用注入同样通过（日志 `shortcut:0+171 trigger function:launch_split_screen_to_left result:true`）。不修改/重签 `framework-ext-res.apk`。

放大窗口键（HID `0x0c0394`）用 `FULLSCREEN`（`KEYCODE_FULLSCREEN` = 325）作为载体键码。HyperOS 自带的 Meta+Up 规则（`KeyboardCombinationRule` 的 type 10）调用 `ShortCutActionsUtils.triggerFunction("launch_app_full_window", …)`，会把焦点窗口从自由窗口（`windowingMode=5`）放大回全屏（1），也会退出分屏（6）；真机在小米社区里实测 `shortcut:65536+19 trigger function:launch_app_full_window result:true`。但单独的 `KEYCODE_FULLSCREEN` 没有处理者：在悬浮窗里注入 325 只有 `MiuiInputKeyEventLog`，窗口仍是悬浮窗。`framework` 因此在同一个 `KeyboardCombinationManagerStubImpl.interceptKey` 补丁里处理 325：首次 ACTION_DOWN 调 `ShortCutActionsUtils.triggerFunction("launch_app_full_window", "0+325", Bundle(), false)`，repeat 不再触发，171 的分屏分支保持不变。两个键共用 `miuiservices.py` 的 `tb710fuHandleKeyboardKey`；`framework.py` 的 `EXTRA_KEYS` 增加 `('0x0c0394', 'FULLSCREEN')`。

AI 键（HID `0x0c0398`）在 keylayout 里映射为 `MI_AI`（`KEYCODE_MI_AI` = 690）。`MI_AI` 是本版本框架 KeyEvent 认的符号名，handler 是小米 `MiuiKeyShortcutRuleManager` 的 `MiAiKeyRule`：走 `ShortCutActionsUtils.launchVoiceAssistant` 启动 `com.miui.voiceassist/.VoiceService`，不是联想原厂的私有 507。小米平板 8 的 `device_features` 没打开 `input_shortcut_support_ai_key`，`MiuiKeyShortcutRuleManager.SUPPORT_AI_KEY_FUNCTION` 为 false 时会跳过配置里已有的 690 single-key 规则；所以 `framework` 同时在 `product/etc/cust_features/device_features.xml` 和 `CustFeatureResolveHelper` 读取的 `/mi_ext/product/etc/cust_features/device_features.xml` 覆盖文件里把该特性设为 true。默认单击行为是小米原生的 `launch_ai_memory`（小爱记忆），长按默认 `launch_voice_note`（语音笔记）。`framework.py` 的 `EXTRA_KEYS` 增加 `('0x0c0398', 'MI_AI')`，特性开关与手写笔 MIPP 覆盖分别校验、分别记录结果：AI 项无效只跳过 AI 键，不影响原有手写笔配置写入（#188）。

开启 `input_shortcut_support_ai_key` 后，设置里会露出小米原生 AI 键设置页（`com.miui.securitycore` 的 `GestureShortcutAiKeySettingsActivity`）。`OS4.0.14.0.XPZCNXM` 的 `product/app/SecurityCoreAdd/SecurityCoreAdd.apk` 把这些页面的字符串资源（`gesture_shortcut_ai_key_*`）留成了占位符 `a`/`a1`…，而原厂 `MiuiSecurityCoreOverlay.apk` 只有 dimen/drawable/raw、没有文字翻译。`framework` 因此再加一个静态 product overlay `TB710FUAIKeyChineseOverlay.apk`（`tools/tb/aikeyzh.py`，priority 2000，target `com.miui.securitycore`），只覆盖设置页可见的中文标签（AI键 / 短按 / 长按 / 超级小爱记忆 / 语音笔记等）。设置应用里那一行入口的文字是它自己的 `com.android.settings:string/ai_key_settings`（同样是占位符 `a`），所以另有一个 `TB710FUAIKeySettingsChineseOverlay.apk`（target `com.android.settings`，priority 2000）把它改成 `联想键盘AI键自定义设置`。两者都复用 `brightness.package_overlay` 的签名打包，只改文字资源，不改 SecurityCoreAdd.apk 或 Settings.apk。

## 可选精简（`framework --debloat`、`--edge-apk`、`--chrome-apk`）

默认构建不删任何预装应用。`framework --debloat` 按组删 product 里的应用目录（`tools/tb/debloat.py`），只写 `--debloat` 就是标了“默认”的五组；
也可以写组名列表，例如 `--debloat=default,+games`、`--debloat=-xiaoai`。这个小米版本里没有的目录跳过并记进 `framework.json`。
删掉的应用不会让 `/data` 变大（super 里的分区按内容大小建），省下的是第一次开机安装 data-app 的时间和系统应用的常驻进程（小爱两个进程合计约 500 MB PSS）。

| 组 | 默认 | 删除的目录 | 影响 |
|---|---|---|---|
| `xiaoai` | ✔ | `priv-app/VoiceAssistAndroidT`、`app/VoiceTrigger`、`data-app/VoiceAssistProxy`、`data-app/MIUIXiaoAiSpeechEngine`、`overlay/VoiceAssistAndroidOverlay` | 原装键盘 AI 键默认打开小爱，删后没有反应 |
| `tracking` | ✔ | `app/AnalyticsCore`、`app/MSA` | 小米使用统计上报、系统广告（两个常驻进程）；不影响小米账号、云服务、推送 |
| `familyguard` | ✔ | `priv-app/kidspace`、`app/MIUIgreenguard` | 儿童空间、家人守护（设置里的“安全守护”：家长用小米账号远程看孩子设备的位置、管使用时长、防诈骗提醒） |
| `thirdparty` | ✔ | `data-app/com.netease.cloudmusic`、`com.kmxs.reader`、`net.huanci.hsjpro`、`iFlytekIME` | 网易云音乐、七猫小说、画世界 Pro、讯飞输入法；搜狗、百度输入法保留（百度提供随手写的手写识别） |
| `xiaomi` | ✔ | `data-app/MiShop`、`MIpayPad_NO_NFC`、`OS4VipAccountPad`、`MIUIHuanji`、`XMRemoteController`、`MiRemoteControl`、`MIUIGameCenterPad`、`MIUIDuokanReaderPad`、`MIUIEmail`，`priv-app/MIUIYellowPagePad`、`app/MiBugReportOS4` | 商城、钱包、会员、换机、遥控器、游戏中心、多看、邮箱、黄页、问题反馈（平板没有红外、NFC、通话） |
| `games` | | `priv-app/MiniGameService`、`priv-app/MiGameCenterSDKService` | 小米渠道版游戏的登录和支付要用游戏 SDK 服务 |
| `pc` | | `data-app/WpsLauncher`、`CadLauncher`、`CAJLauncher` | 小米 PC 模式里的 WPS PC 版、CAD 看图、CAJ（约 1.3 GB） |

**升级时**（参考平板 `flash --stage system` 实测）：没更新过的 `priv-app` / `app` / `overlay` 应用随系统分区一起消失；
`data-app` 里的应用第一次开机时已经装成普通应用，还有在应用商店更新过的系统应用（例如小爱、AnalyticsCore、MSA，更新版在 `/data/app`），
升级后都留着，变成普通应用（不再有系统标记）：在设置里卸载，或 `adb uninstall <包名>`。全新刷入时不会装上。

不删的：电话相关、WebView、谷歌服务、安全中心、设置、桌面、主题、小米互联（MiLink / Mirror）、查找设备（小米账号登录要用）、
本项目加的人脸 / PC 引擎 / 微距，以及打了规格补丁的 HTMLViewer。

`--edge-apk <文件>` 用 Microsoft Edge 替换小米浏览器（删 `priv-app/MIUIBrowserPad`）：放进 `product/data-app/MicrosoftEdge`，
第一次开机装成普通应用，可以卸载、可以在应用商店更新。微软不提供安卓安装包的直接下载、许可也不允许本项目转发，所以 APK 由用户自己提供
（例如在装了 Edge 的设备上 `adb shell pm path com.microsoft.emmx` 后 `adb pull` 出 base.apk）。构建时核对：包名 `com.microsoft.emmx`、
带 arm64-v8a 库的完整单个 APK（Google Play 拆分安装导出的 base.apk 不行）、签名证书的 sha256 等于微软 Edge 的（`debloat.EDGE_SIGNERS`），
`framework.json` 记下 APK 的 sha256。

参考平板实测（`flash --stage system` 升级）：Edge 在升级后的第一次开机就从 `data-app` 装上（普通应用、可卸载），小米浏览器因为在应用商店更新过而留下；
卸掉它以后 Edge 自动成为默认浏览器，点链接打开 Edge（第一次会弹 Edge 自己的隐私声明）。

`--chrome-apk <文件.apk|文件.apks>` 用用户提供的 Chrome 替换小米浏览器，与 `--edge-apk` 互斥，且不要求启用 `--debloat`。
接受可独立安装的完整 APK，或只含平铺 APK 文件的 `.apks` ZIP（一个 base 和全部依赖分包；不接受 bundletool 的多设备变体归档）。
工具逐个验证 `com.android.chrome`、相同 versionCode、固定证书 SHA256、有效签名，以及仅 arm64-v8a 的原生库；
`requiredSplitTypes`、`uses-split` 和 `configForSplit` 的依赖必须齐全，不支持需要外部 TrichromeLibrary 的版本。
证书固定值来自已核对的用户样本 Chrome 159.0.8154.112（`tools/tb/chrome.py`）。不合并、不重签任何 APK。

分包放在 `product/data-app/split-Chrome/`：`base.apk`、`split_chrome.apk`、`split_on_demand.apk` 和所提供的配置分包。
这是维护者阅读 OS4.0.12/4.0.14 的旧 `PreinstallApp` 得出的建议（#287）：只有以 `split-` 开头的目录才会复制全部组件；
普通 `Chrome/` 目录只会识别 `Chrome.apk`，因此仅用于独立 APK。

实测首发 API 35 的 TB710FU 会启用新版 `MiuiPreinstallHelper`（条件为 `DEVICE_INITIAL_SDK_INT > 33`），
平台 legacy 列表默认为空，分包会直接从 `/product/data-app` 运行，Chrome 报原生库 namespace 不可访问而闪退；
同一套完整四分包用 PackageInstaller 装到 `/data/app/` 后网页及重开正常。
选择 Chrome 时，构建在 `miui-services.jar` 的 `MiuiPlatformPreinstallConfig` 中只注册本次 Chrome 的精确目录到 legacy 列表，
并同步 `needLegacyPreinstall` 的路径及包名判断，沿用系统已有的整目录复制、签名/版本比较、历史记录和失败恢复。
系统在首次开机将 APK 原字节复制到 `/data/app/`，产品目录只保留安装源，不修改原生库或放宽隔离。
两处补丁锚点或 dex 布局不符即停止 Chrome 构建；未选择 Chrome 时不加此补丁。
2027-01-02 在 TB710FU / OS4.0.14.0.XPZCNXM 上清数据首启验证通过：Chrome 159.0.8154.112（815411204）的
base、chrome、on_demand、config.zh 四组件均自动安装到 `/data/app/`，大小及 SHA256 与原始 APKS 一致，
没有补装 APK；可设为默认浏览器、打开网页，强制结束后冷启动正常，检查时没有 Chrome 崩溃记录。
这是该设备、系统和四分包组合的验证，不覆盖独立 APK、其他版本或升级迁移。
升级沿用原有版本策略，不承诺把旧的同版本 product 安装自动迁移；验证新流程需清数据首启。
`framework.json` 记录复制策略及每个 APK 的名称、split、字节数和 SHA256；`package` 拒绝旧的无复制策略记录，要求 find / nofind 的全部 Chrome 组件一致。

升级时，已在应用商店更新过的小米浏览器可能继续留在 `/data/app`，需要用户卸载；默认浏览器选择也可能需要在系统设置中改为 Chrome。
浏览器 APK 由用户提供，本仓库不下载或分发。

工具包菜单 `s` 设置精简和浏览器选项（存在 `work/build-options.json`），之后每次 `m` 构建的两个 `framework` 步骤都带上。

## 下一步

- **#6（vendor/odm）✅**：`tb710fu.py vendor`。
  - vendor 修改 `etc/fstab.qcom`：每个逻辑分区加一条 erofs 条目，`avb=` 保留；
  - 刷新率（#97）：yupei 原版 ODM 启用 `ro.vendor.fps.switch.default=true`。构建时核对 TB710FU 的 `build.prop` 和联想显示属性映射，再补入开关并为该键添加 `vendor_display_prop` 的精确布尔映射。已有冲突配置或文件结构不匹配时保留原件，在终端和 `vendor.json` 记录原因。联想 495 + OS4.0.12.0.XPZCNXM 已在交互中验证 90/120 Hz；519 和交互时达到 144 Hz 仍待验证。
  - 144 Hz（#97）：装 yupei OS4.0.12.0.XPZCNXM 的 `displayfeature` AIDL HAL（`vendor.xiaomi.hardware.displayfeature_aidl-service`、
    它要的 odm 库，`libc++.so` 按 ELF 动态段改名为 `libcxx.so` 一起装，联想 vendor 里没有这两个库）。文件从导入的小米底包里取、逐个核对 sha256；
    给它独立的 SELinux 域 `tb_displayfeature`（参照 yupei 策略里它自己的 `vendor_hal_displayfeature_xiaomi_default`，只保留联想 vendor 和平台都有的类型：
    vndbinder / hwbinder、显示属性和数据目录、SurfaceFlinger / system_server / 设置的调用；借联想显示 HAL 的域时打不开 `/dev/vndbinder`，服务一启动就退出。
    平台类型按 vendor 的 `plat_sepolicy_vers.txt` 取版本，先在 `plat_pub_versioned.cil` 里核对存在；和 yupei 系统侧策略联编通过，neverallow 与不加时同为 84 处）和 6 个显示属性（`build.prop` 按键判断，已有不同的值时保留原值并在报告里列出）。yupei 的 `debug.sf.set_idle_timer_ms=1100` 不加：它让 SurfaceFlinger / MI-SF 在最后一次触摸约 1 秒后降到最低渲染帧率（120 Hz 档下 40 帧），不管用户选了多少 Hz；联想原厂 vendor 没有空闲计时器（#282）。
    任何一项对不上都整体跳过 HAL，原因记进 `vendor.json`；`vendor.json` 记下所用小米底包的目录。
    framework 只在同一个已验证版本上给 `device_features/yupei.xml` 的 `fpsList` 加 144（90 总是去掉，见下面 #160）；`package` 发现 framework 加了 144、
    但 vendor 没装 HAL 或用的不是同一个小米底包时拒绝打包（否则设置里有 144 Hz、选了不生效）。
  - 查找设备（#89）：小米的 `com.xiaomi.finddevice` 在类初始化里每秒找一次 `vendor.xiaomi.hardware.aidl.mtdservice.IMTService/default`
    （找不到再找 HIDL 版），找不到就一直等：碰到它的线程全部卡住（推测是 ANR 的来源），日志里每秒刷 SELinux 拒绝。小米的 `/odm/bin/mtd`
    依赖小米 TEE 里的 TA，联想固件上没有，搬过来也用不了。vendor 步骤加一个空的 IMTService（`tools/mtdstub/`，只链接 `libbinder_ndk`）：
    每个调用立即返回空字符串、-1、false、空数组或空结果，不保存任何东西、不编造设备身份。按反编译，查找设备拿到空 FID 后会判定没有 TEE 凭据，
    改用小米服务器发的软件凭据（它给没有 TEE 的设备准备的路径）；**这条路径还没有真机验证**，真机只验证了服务注册、mtdservice 拒绝消失、
    查找设备页面能正常进出、没有 ANR，在查找设备里真正开启还没试过。不能抛 service-specific 异常：查找设备只捕获 `RemoteException`，会崩溃。
    加进去的：`bin/hw/vendor.xiaomi.hardware.aidl.mtdservice-stub`（仓库里编好的二进制，sha256 见 `tools/mtdstub/mtdstub.sha256`，NDK 30.0.16248370 下
    `tools/mtdstub/build.sh` 用 NDK 重新编译应得到同一个文件）、`etc/init/…-stub.rc`（`class hal`，`user nobody`）、VINTF 片段（V1，
    vendor 进程注册 VINTF 服务必须声明）、`vendor_file_contexts`/`vendor_service_contexts` 各一行、`vendor_sepolicy.cil` 里自己的域
    `tb_mtdstub`（只有 init 启动、向 servicemanager 注册，以及 platform_app、system_app、system_server 查找和调用）。平台类型按
    `plat_sepolicy_vers.txt` 的版本取名（联想 495 是 34.0），构建时核对 `plat_pub_versioned.cil` 里有这些类型。
  - 双击亮屏（#119）：小米设置的「双击亮屏」由 `TouchWakeUpFeatureManager` 调触控 HAL `vendor.xiaomi.hw.touchfeature.ITouchFeature/default`
    的 `setModeValue(0, TOUCH_DOUBLETAP_MODE=14, 1/0)`，而且只在 `ro.vendor.touchfeature.type` 第 0 位为 1 时才调；联想 vendor 没有这个 HAL，
    联想触摸驱动的开关是 `/proc/gesture_control`（root 所有，init 改不了它的属主）。vendor 步骤加一个 ITouchFeature V1（`tools/touchstub/`，
    做法同上）：只实现双击这一项，写 `/proc/gesture_control` 的 `1`/`0` 并能读回；其它 setter 返回 -1，getter 返回 0、空串或 4 个 0
    （Java 端 `getModeValue` 按 4 个 int 读），回调只登记不调用。服务以 root 跑在自己的域 `tb_touchstub`，策略只多一条写 proc 文件；
    `ro.vendor.touchfeature.type=1` 标成 `vendor_public_vendor_default_prop`（QTI 公开的 vendor 属性，system_server 和设置能读）。
  - 游戏触控模式（#246）：安全中心的游戏加速经 `miui.util.ITouchFeature.setTouchMode(TOUCH_GAME_MODE=0, 1/0)` 发给同一个 HAL；
    联想原厂 ZUXOS 的 `ZuiModeManagerService.setTouchWorkMode` 在游戏开始 / 结束时往联想触摸驱动的 `/proc/game_mode` 写 `1`/`0`
    （lwky 旧包的 rc 也把小米「高触控采样率」接到这个节点）。touchstub 把模式 0 也接到 `/proc/game_mode`，读写方式同双击；
    这个节点和 `/proc/gesture_control` 一样是普通 proc 文件，策略不用改。驱动里游戏模式具体改了什么（采样率、防误触）没核对；
    安全中心「高级设置」里的跟手度、灵敏度等是模式 10000 以后的项，仍返回 -1。
    真机（12/28，参考平板，植物大战僵尸 3 从游戏空间启动）：进游戏时安全中心 `setTouchMode(0, 1)` 成功，退出时 `resetTouchMode(0)`（display 0）成功；
    同时下发的模式 1、2、3、7 返回 -1（预期），对 display 1 的 reset 也返回 -1（平板只有一块触摸屏），只多一条错误日志。
    shell 读不到 `/proc/game_mode`（proc 权限），节点值以服务返回成功为准；手感差别没比较。
  - 充电保护（#207）：安全中心（MIUISecurityCenterPad）的「始终充电保护」只在 `persist.vendor.smartchg` 第 4 位（16）为 1 时出现，
    开启时经 `miui.util.IMiCharge.setMiChargePath("smart_chg", (80 << 16) | 0x11)` 发给 `vendor.xiaomi.hardware.micharge.IMiCharge/default`（AIDL V2），
    关闭写 `0x10`；小米的 HAL 写小米充电驱动，联想 vendor 两者都没有。联想原厂的充电保护（ZUXOS 设置）在 system_server 里调联想电池 HAL
    `vendor.lenovo.hardware.battery.IBattery`：到上限 `setBatteryChargeDisabled(true)`（适配器继续供电），关机充电用
    `setBatteryProtectedLevel(100000 + 下限×1000 + 上限)`（关闭 95100）。vendor 步骤加一个 IMiCharge V2（`tools/micharge/`，做法同上）：
    只认 `smart_chg` 的 0x11（上限 L）和 0x10，转成联想 HAL 的固件区间 `[L-5, L]`，并在电量到 L 时停止充电、降到 L-5 时恢复；
    电量在每次 power_supply uevent（EPOLLWAKEUP，处理完才允许休眠）和至少每分钟读一次。其它调用的回复和没有服务时一样（字符串 null、整数 -1、
    设置失败、`isFunctionSupported` 只对 `smart_chg` 为 true），system_server 不会因此走新的分支。服务以 system 跑在 `tb_micharge` 域：
    联想电池 HAL 的客户端（`hal_lenovobattery_client`）、读 uevent、`block_suspend`；`persist.vendor.smartchg=16`（yupei odm 的值）标成
    `vendor_public_vendor_default_prop`。不做智慧充电保护（按充电习惯限 80%，要小米固件学习）：页面上仍会列出这一项，选了服务不接受，充电照常。
    真机（参考平板，OS4.0.14.0）：选「电池健康保护」后联想 HAL 记 `set Battery protected : 175080`，接适配器充到 80% 停止充电（status 4），切回「正常充满」后 `set Battery Charge disabled status: 0`、`95100`，立即恢复充电。
  - 旁路充电（#219）：安全中心「省电与电池 → 充电功能」里的「智能充电」开关（小米内部叫 side road charge / 旁路充电）只看 `persist.vendor.smart.bypass.plus` 是否非空（格式 `开关,触发电量[,场景…]`，
    开关本身存在 `Settings.Secure` 的 `key_security_side_road_charge_state`）；小米平板 8 的 odm 没有这个属性，所以原生不显示。
    打开后由安全中心的 SideRoadChargeManager 决定时机（插着适配器、在游戏等场景里、电量不低于触发电量），开始时写 `smart_chg = 0x401`、结束（拔线、离开场景、关开关）写 `0x400`。
    vendor 加 `persist.vendor.smart.bypass.plus=0,80`（默认关、80% 起，只读；安全中心回写会被拒，它会吞掉这个错误），IMiCharge 服务收到 0x401 后
    调联想 HAL `setBatteryChargeDisabled(true)` 一直到 0x400（不论充电保护上限）；电量掉到 20% 以下（适配器带不动负载）自动退出旁路、恢复充电。
    读不到电量连续 3 次也退出旁路。旁路状态只在内存里：服务重启后恢复充电（安全中心仍以为开着，偏安全）。
    安全中心按 `getMiChargePath("sconfig")`（小米温控场景，游戏时由小米温控写）判断场景；联想 vendor 没有，服务返回空 → 场景 -1，而属性里没写场景列表时
    它认为「所有场景」都可以：所以这里的旁路是「插着适配器、电量 ≥ 触发电量、开关开着」就生效，不分是否在玩游戏（推测，按反编译）。
    `getMiChargePath("smart_chg")` 仍只返回充电保护的值。
    其余没实现的方法照服务不存在时的样子回（字符串 null、整数 -1、setter 失败），只有 33/34/36/37/38 回 0（#255）：框架 `IMiCharge` 的
    `isBatteryLifeFunctionSupported` / `isDPConnected` / `isUSB32` / `isWirelessChargingSupported` / `isWiressFwUpdateSupported` 把非 0 当 true，
    回 -1 时安全中心会显示「无线反向充电」「无线充电固件升级」。
    真机（12/28，参考平板，电量 100%、插着适配器）：开关出现；打开后安全中心写 1025（0x401），服务停充，`dumpsys battery` 从「已充满」(5) 变「不在充电」(4)、
    状态栏电池图标不再带闪电；关掉写 1024（0x400）后立即恢复 5。触发确实不分是否在游戏里（在电池设置页就触发了）。
    没测：电量掉到 20% 以下、读不到电量时自动退出（需要长时间放电）；适配器带不动负载时电池是否放电。
    三个服务共用 `vendor.py` 的 `apply_stub`：所有检查在第一次写入前做完，vendor 里已有同名服务、文件、类型或属性就原样保留并说明原因。
    AOD（息屏显示）不做：屏是 LCD，联想原厂 `ro.vendor.config.lgsi.aod.support=0`。
    离线：联想 495 vendor + 小米 OS4.0.12.0 的系统侧策略用 secilc 联编通过；完整 neverallow 检查和不加时一样（原有 84 处，开机现编时跳过），没有新增。
  - 杜比 / 音质音效（#173）：联想 vendor 的杜比 DAX3 整套都在（`soundfx/libswdap.so`，效果 UUID `9d4921da-8225-4f29-aefa-39537a04bcaa`；
    DMS `vendor.dolby.hardware.dms@2.0-service`；调音 `/vendor/etc/dolby/dax-default.xml`），驱动它的联想杜比应用在 system/product 里，被小米系统换掉了。
    小米 yupei 的杜比也是 DAX3、同一个效果 UUID，没有单独的杜比应用：音质音效（`com.miui.misound`）用 DAX 参数（5 = 设置，`0` 开关、`0x0A000000` 配置档、
    `0x01000000` 配置档参数）直接驱动，system_server 的 `DolbyEffectController`（miui-services）按外放/耳机/蓝牙/USB 用参数 4 选调音设备
    （`default_internal_speaker`、`default_headphone`、`default_bluetooth`、`default_usb`，联想的 `dax-default.xml` 里也是这些名字）。
    两边都只在 `ro.vendor.audio.dolby.dax.support=true` 时启用，而联想策略只让音频进程读 `vendor_audio_prop`：音质音效读不到任何音效开关，
    「音效模式」下拉框被删掉后又去读它的值，打开就崩（`h.i.M0` 的 NPE）。vendor 步骤加 `ro.vendor.audio.dolby.dax.support=true`（`ro.vendor.audio.` 前缀
    本来就标成 `vendor_audio_prop`），并照 yupei 让 bluetooth、bootanim、platform_app、priv_app、system_app、system_server 读 `vendor_audio_prop`
    （联编 neverallow 与不加时相同，84 处）；不给第三方应用读，不改联想的调音文件。
    平板上只读核对过：shell 建的 DAP 认 DAX 参数（9 个配置档，参数 4 返回 0，DMS 随即下发外放调音参数）。
    配置档编号两边不同：小米界面的「智能 / 影院 / 音乐 / 人声」是 0、1、2、8，联想文件里 0–2 相同，8 是 Game、Voice 在 3
    （这台平板的音质音效页面不显示这几个选项，走不到）。
    真机（参考平板）：开机时小米 audioserver 打开 DAP（`dolbySetupDaxEffect(): set dolby enable: 1`），音质音效打开显示「杜比全景声」。
    音质音效还要一个小米音效：均衡器每个频段同时写杜比和它，「音效选择」（杜比 / 小米音效 / 关）开关它们。用哪个由 `ro.vendor.audio.soundfx.type` 决定：
    不设（联想）是 Dirac（`android.media.audiofx.DiracSound`），联想没有它的库，构造抛异常、没人接，点「均衡器」就崩；而「音效选择」的处理函数不管设置，
    直接把它当成 `MiSoundUtils` 用，换任何一项都崩（`ClassCastException: d0.f cannot be cast to d0.d`）。设成 yupei 的 `mi` 用 `android.media.audiofx.MiSound`
    （`5b8e36a5-144a-4c38-b1d7-0002a5d5c51b`），联想也没有，`MiSoundUtils` 构造时吞掉异常、之后用空对象，主页面打开就崩。
    所以 vendor 在杜比那一步之后加 `ro.vendor.audio.soundfx.type=mi` 和一个占位音效 `tools/misoundstub/`（`/vendor/lib64/soundfx/libtbmisoundstub.so`，
    登记进有杜比 DAP 的 `audio_effects.xml`，权限和标签同 `libswdap.so`）：MiSound 设的参数（整数 id；`{id, 序号}` 的小数字符串或字节，如频段电平、
    耳道扫描值；耳机列表）存了再原样返回，没设过的返回 0 或 "0.0"，所有实例共用；不处理声音（启用时 `process` 原样拷贝输入）。只有音质音效读这个属性。
    选「小米音效」等于关掉杜比、不加任何音效。结构体按 AOSP `system/audio_effect.h`、`hardware/audio_effect.h` 写，静态断言固定 arm64 布局；
    平板上以 shell 加载、按 `MiSound` 的字节格式测过参数读写、两种格式的原样拷贝和叠加、存满和超长等错误请求（273 项全过）。
  - 屏幕方向 / 左右声道：平板四个喇叭（联想 PSREF：2 个高音、2 个低音）各有一颗 Awinic aw882xx 功放（i2c 1-0034…0037），播放时四颗都启动；
    输出流是立体声。联想音频 HAL（`audio.primary.pineapple.so` + PAL）收 AOSP 的 `rotation=<度>` 和联想自己的 `screen_rotation=<度>`
    （都经 `AudioSystem.setParameters`）。`screen_rotation=` 交给联想加的 PAL 函数 `pal_set_degree`：只接受 0 和 180（横屏的两个方向，
    180 让 Awinic DSP 对调左右声道，`aw_ar_dsp_write_spin`），90 / 270（竖屏）报 `screen_rotation set error`，原厂一样；
    它记下最后的值，开始播放、换输出设备时再设一次，所以没声音时发的也不丢。联想原厂 `AudioService` 在 ZUI 功能 `ZuiChannelRotation`
    开着时打开旋转监听（`mMonitorRotation`），`RotationHelper` 每次屏幕旋转两个都发：`publishRotation`（AOSP）和 `publishRotationEx`
    （`screen_rotation=`，显示方向 0→270、1→0、2→90、3→180）。小米这里是 AOSP 的：只在 `ro.audio.monitorRotation=true` 时监听（没设），
    也没有 `screen_rotation`，HAL 一直停在 0：倒着横拿时左右声道是反的。framework 步骤（`tools/tb/audiorotation.py`）照原厂做：
    system `build.prop` 加 `ro.audio.monitorRotation=true`，`services.jar` 的 `RotationHelper.publishRotation(int)` 开头先调新类
    `TbAudioRotation`（照联想的映射发 `screen_rotation=`，不抛异常）。真机：旋转时日志 `AudioService.RotationHelper: screen_rotation=…`，
    横屏 `screen_rotation=0 set ok`；分声道测试音 + 麦克风录音确认两侧高音（8 kHz）、低音（1 kHz）都在响。
  - 喇叭保护的出厂校准（`/mnt/vendor/persist/factory/audio/aw_cali.bin`，标签 `mnt_vendor_file`）音频 HAL 读不到（SELinux 拒绝，`cali_re get re from file failed`）；
    联想原厂 vendor / system / system_ext / product 策略都没有放行这条，备份里的标签是原厂状态，推测原厂也一样，没改。
  - 自动亮度（#134）：小米 `miui-services.jar` 的 `RampRateController` 在自动模式（`auto_brightness_rate`）按尼特曲线算渐变速率，
    要用 `DisplayDeviceConfig.getNitsFromBacklight()` / `getBrightnessFromNit()` 在亮度和尼特之间换算，最后取 `MathUtils.max(速率, 1/4095)`。
    这块屏既没有带 `<screenBrightnessMap>` 的 `display_id_*.xml`，`config.xml` 的 `config_screenBrightnessNits` /
    `config_screenBrightnessBacklight` 也是空的，两个换算都返回 -1，速率成了 NaN；`MathUtils.max` 写的是 `a > b ? a : b`，
    和 NaN 比较为假，于是取下限 `1/4095`（`2.4420026E-4`）：背光每秒只变 1 级。手动亮度不走尼特曲线，所以正常。
    联想原厂把这两个数组放在 product 的静态 overlay（495 是 `LgsiFrameworksOverlay.apk`，背光 0–255 对应 0–800 nits，16 个点；
    2.5.02.089 有两个 overlay，取 `android:priority` 更高的 `TopazPrcFrameworksOverlay.apk`，priority=3000），
    换成小米 product 后就没了。另外 MIUI 的 `BrightnessSynchronizer` 把背光整数域映射为 `1..4095`（0 对应 -1.0、`MIUI_BRIGHTNESS_ON=4095`），
    直接沿用 0–255 会导致 `constrainNitsAndBacklightArrays()` 抛异常、无法开机。vendor 步骤从这台平板的联想 product（`pull` 取出的 `product.img`）
    里找出给 `android` 设这两个数组的最高优先级 overlay，将 0–255 线性缩放到 `1–4095`，生成静态 overlay `overlay/TB710FUBrightnessOverlay.apk`
    （apktool 打包、固定时间戳不压缩、zipalign、AOSP 测试密钥 v2/v3 签名（禁用 v1/v4），读回核对数组），放进 vendor，标签照 vendor 已有 overlay（`vendor_overlay_file`）。
    不按面板 ID 写死。写入前核对：首点背光不大于 1、末点是 255 或 4095、两数组等长严格递增（12-bit 下前两点不能同时为 0 和 1）；
    出现以下情况时会跳过并说明原因：vendor 机型不匹配、没有 `/overlay` 或已有同名文件；
    vendor 最高优先级 overlay 已针对 `android` 全部给出通过 MIUI `1–4095` 校验的亮度映射（或无法比较 `priority` 但所有命中映射均通过该校验）；
    vendor 或联想 product 中同时声明了这两个数组名称的 overlay 针对 `android` 在限定符目录（如 `res/values-night`）定义了亮度数组；
    vendor 存在不合格映射且 `priority` 无法比较，或最高优先级映射中存在不合格项但 `priority` 已达 9999 无法分配更高合法优先级；
    联想 product 里找不到，或联想 product 中多个不同值的 overlay 存在无法比较的 `priority` 或同最高优先级给了不同值
    （若 vendor 已有针对 `android` 的亮度映射，仅当其最高优先级中存在不满足 `1–4095` 校验的项且可分配更高合法优先级时，才会继续生成并以更高优先级覆盖）。
    已在 ZUXOS 2.5.02.089 真机验证（#136：`rate` 由 `2.4420026E-4` 恢复至 `0.13718079`）。
  - 做法是用 e2fsprogs 原地修改 ext4（先 `e2fsck -E unshare_blocks` 去掉 Android 的块去重，再用 debugfs 替换文件，保留权限、属主和 SELinux 标签，最后收缩）；
  - odm、vendor_dlkm、system_dlkm 原样；四个镜像都去掉了 AVB footer，由构建重签；
  - 用 CN 414 实测：3820 个条目里只有 fstab 不同，`e2fsck -fn` 干净，vendor 从 1.8 GB 变成 2.0 GB（拆开共用块后多出约 250 MB）；
  - 第一版不加小米 HAL。
  - `vendor.qesdk-securitymgr` 的 seccomp 规则 `/etc/seccomp_policy/qesdksec.policy` 补一行 `lseek: 1`（#218）：联想 414、495 的这份规则都缺 lseek
    （同目录给普通服务用的 `qesdk.policy` 有），服务一启动就被 minijail 杀掉（`libminijail: blocked syscall: lseek`），init 每 5 秒左右重启一次；
    测试者平板上一个正在退出的实例卡在 `smcinvoke_release`（D 状态），之后每次休眠都冻结失败、一夜掉电多。只加这一行，文件其余不动，
    只验证了 lseek（这份规则比 `qesdk.policy` 还少 exit_group、rt_sigreturn、tgkill 等，日志里没见到被拦，先不加）；已有 lseek 或没有这份文件时跳过，结果记在 vendor.json 的 `qesdksec_lseek`；
- **#7（框架侧）✅**：`tb710fu.py framework [--no-finddevice] [--debug]`，用 erofs-utils 解包再重新打包（每个文件的 uid、gid、mode 和 SELinux 标签都取自小米原镜像，新加的文件指定从哪个文件取）。
  - **system**：
    - `build.prop` 注掉 `media.settings.xml`（联想 vendor 没有 `media_profiles_vendor.xml`，zygote 会 abort）；
    - 联想手写笔蓝牙 HID（#87）：框架侧逐项确认四项 MIPP 布尔配置均唯一后，关闭这四项并写入原生 SKU 解析器的配置位置。vendor 侧检查蓝牙 rc，仅在找到唯一的目标服务且没有已有 MIPP 配置时追加 init 动作，运行时限于 TB710FU + yupei。两侧分别在构建输出及各自的 JSON 中记录应用结果或跳过原因。联想 495 + OS4.0.12.0.XPZCNXM 上已验证单击返回、双击截图、三击回桌面和长按最近任务；其他组合仍需实机验证。
    - 加 Lenovo Tab Pen Plus 按键映射；
    - 加磁吸皮套按键映射 `hall_irq.kl`（#54）：霍尔传感器 `hall_irq` 合 / 开时发的是按键 252 / 253，不是 `SW_LID`，安卓的合盖休眠收不到；映射成 `SLEEP`（合上）/ `WAKEUP`（打开）。合 / 开对应哪个码按 `getevent` 抓到的顺序推断，真机核对；
    - 不加 lwky 的 `tb710fu.rc`：它的 `/proc` 写入都被 SELinux 拒绝（#119）；双击唤醒由 vendor 的 ITouchFeature 服务接管（见 #6）；
    - `product/pangu/system` 和 mi_ext 的系统权限文件移进来。小米 vendor 开机时会把它们叠上去，联想 vendor 不会；com.tms.* NFC jar 不带。
    - `framework/services.jar` 打“用笔时降刷新率”补丁（#160，`tools/tb/penrate.py`）：联想屏（NT36532 触控显示一体）只在 60 / 120 Hz 下感应得到主动笔，
      90 / 144 Hz 下笔没有任何笔输入事件（手指正常）。联想原厂功能清单 `ZuiSpecialPenRefreshRate` 写明是屏幕硬件限制，原厂由联想
      InputFlinger（`InputDispatcher::pokeUserActivityLocked` → `invokeSfBoost` 119/120）通知联想 SurfaceFlinger（`notifyPenEvent`，`SpecialPen`）在用笔时换到笔能用的刷新率，
      `ro.surface_flinger.set_pen_timer_ms`（原厂 10000）后恢复；刷机后这两者都是小米的。原厂有两个触发：笔的触摸事件（119），
      以及触控芯片在笔靠近时每帧发一次的 KEY 249（120，`ZuiSpecialPenReadyJudge`：“刷新率感应不到笔时”用）。参考平板实测 144 Hz 下笔靠近时
      笔设备没有任何事件，触摸屏设备每秒 144 次 KEY 249 按下/抬起，内核日志 `nvt_check_stylus_state: Enter stylus mode`。
      249 在任何 keylayout 里都没有映射（KEYCODE_UNKNOWN），原厂和这里都照常发给应用。
      补丁：`InputManagerService.notifyStylusGestureStarted`（InputReader 在笔手势开始时调用）和 `interceptKeyBeforeQueueing`
      （KEY 249 按下且没有键码，在调用窗口策略之前）调新加的 `com.android.server.display.mode.TbPenRefreshRate`，
      在 BackgroundThread 上经小米 `DisplayModeDirectorStub.setLockedMaxRefreshRate` 把上限设为 120 Hz（用户选的是 90 Hz 时 60 Hz；每次笔事件重新读设置，上限变了才通知小米），
      最后一次笔事件 10 秒后去掉上限；输入线程最多每 100 ms 重排一次两个回调。这是小米限制视频刷新率用的同一条投票（MIUI vote，优先级 24，取与用户设置的较小值）。
      原厂另有 `ZuiSpecialPenWidenRange`（60 Hz 上限放宽到 90，给别的机型用），这里不需要。
      90 Hz 下参考平板实测笔悬停、书写时笔设备和触摸屏设备都没有任何笔相关事件（连 KEY 249 也没有），没有可触发的信号；
      联想原厂设置也不提供 90（`/system/etc/performanceconfig.xml` 的 `AvailableRefreshRateListForSettings` 只有 60 / 120 / 144，90 注释掉），
      所以 framework 从 `fpsList` 去掉 90。参考平板升级前选的是 90：刷入后开机仍是 90 Hz（小米 `DisplayModeDirectorImpl` 读 secure 的
      `user_refresh_rate` / `miui_refresh_rate`），打开一次设置 → 显示与亮度 → 屏幕刷新率后，三项（另有 system 的 `peak_refresh_rate`）都变成 144、屏幕 144 Hz。
      同 miui-services 的做法：只让含 `InputManagerService` 的 dex 过 apktool、新类放进同一个 dex（`DisplayModeDirectorStub` 也必须在这个 dex 里，按签名核对 `setLockedMaxRefreshRate(F)V`），jar 逐条重打包，
      去掉旧的 `framework/oat/*/services.{odex,vdex,art}`、`services.jar.prof` 和它们的 `.fsv_meta`；锚点不在就跳过（`framework.json` 的 `penrate`）。
    - `framework/services.jar` 打“联想 Tab Pen Pro 书写震感”补丁（#247，`tools/tb/penhaptic.py`，新类源码 `tools/tb/java/TbPenHaptic.java`，
      `tools/tb/java/build.sh` 用 javac + d8 + apktool 生成 `tools/tb/smali/penhaptic/`）：Pro / Pro 2 笔身里有马达，联想原厂 system_server
      （495 services.jar 的 `ZuiPenHapticPolicy` / `ZuiPenHapticService`）经蓝牙 LE GATT 驱动：按蓝牙名认出 Pro 笔后 `connectGatt`，
      触控 HAL `ITouchscreen.setHaptics(1)`（稳定 AIDL，事务 14；联想 vendor 策略已把 system_server 列入 `hal_lenovotouchscreen_client`），
      开关特征 `0000000e-000f-11e1-9ab4-0002a5d5c51b` 写 `{1}`，触控驱动 uevent（`UEVENT_TO=PEN_FRAMEWORK`，`TYPE=TP`）的 `"0700"+TOUCH_INFORMATION` 写到 `fe41`；
      笔悬停进入时连续特征 `00000006-…` 写 `{波形, 强度, 1, Pro2?1:0}`（波形 32 圆珠笔，静音版 +5；强度 0–5），离开时写 `{0,0,0,0}`，笔自己在书写时播放。
      这里在 `InputManagerService.interceptKeyBeforeQueueing`（KEY 249，笔靠近）和 `notifyStylusGestureStarted` 触发，10 秒没有笔事件就停（笔只在书写时播放，抬笔后晚停不影响；参考平板实测 120 Hz 书写时触控芯片不发 KEY 249，只在 144 Hz 感应不到笔、降到 120 Hz 之前发几次，所以书写中靠每一笔开始的 `notifyStylusGestureStarted` 续上）；已知限制：一笔不抬笔连续写超过 10 秒，这一笔剩下的部分不震，下一笔恢复；改设置（包括关闭）在下一次笔事件时生效，书写中关闭会在下一笔停；
      原厂只在应用名单（`pen_haptic_packages`）里的应用震，这一版所有应用都震。设置用原厂同名的 Settings.Global：`pen_haptic_feedback`（默认 1）、
      `pen_haptic_level`（默认 5）、`pen_haptic_sound`（默认 1）、`pen_haptic_brush`（默认 32）。参考平板只有 Tab Pen Plus（无马达），**没有用 Pro 笔真机测过**，等测试者反馈。
      原厂连上时还做了几步这一版没做：6DOF 开关 `fe41` 写 `{6,0}` 及其通知描述符、打开 `0000000a-…` 通知、向 `00000002-…` 写 `{1}` 请求笔信息；橡皮擦端的波形 35/40。
      测试反馈笔不震时先补这几步。所有步骤都打 `TbPenHaptic` 日志（`adb logcat -s TbPenHaptic`）。
  - **system_ext**：`framework/miui-services.jar` 打护眼（#122）和色温（#139）补丁（`tools/tb/miuiservices.py`）后重新打包；两个补丁都跳过时原样复制镜像。
    HyperOS 的护眼/`displayfeature` 依赖小米的 `display.mistcservice`、面板 LUT 和内核节点，联想 vendor/kernel 没有；
    只换 STC 配置实测黑屏，所以保留 Settings 的小米护眼 UI（`screen_paper_mode` / `advanced_screen_paper_mode`），
    由 `DisplayFeatureManagerService` 把蓝光过滤（`screen_paper_texture_level` / `screen_paper_texture_level_classic`）
    经 `ColorDisplayManager.setNightDisplayActivated` / `setNightDisplayColorTemperature` 同步到 AOSP 夜间显示；
    纸质纹理 `screen_texture_eyecare_level` 不动。
    - 开还是关跟着小米每次交给 `setScreenEyeCare(ZZ)V` / `setScreenEyeCareV4(ZZ)V` 的 `enabled`（两个方法开头各记一次），
      不只看护眼总开关 `screen_paper_mode_enabled`：生效范围选“仅阅读类应用”时总开关一直开着，小米按前台应用的类别
      （`handleAppCategoryChange(V4)`：阅读类 → `applyClassicEyeCare` / `applyRhythmicEyeCare`，其他 → `exitEyeCareV4`）开关效果，
      游戏模式（`handleGameModeChange`）也直接调 `setScreenEyeCare`。原来只看总开关，进过阅读类应用后回到桌面夜间显示不关（#214）。
      开机补的那次同步用开机前最后一次请求，还没有请求时才看总开关；
    - 同步只在 `DisplayFeatureManagerService` 收到 `PHASE_BOOT_COMPLETED`（`mBootCompleted`）后执行，并在那里补一次同步
      （开机前就开着护眼的情况）：更早的 `PHASE_SYSTEM_SERVICES_READY` 收到 `MSG_UPDATE_USERCHANGE` 时第一个用户还没启动，
      `ColorDisplayService.mCurrentUser` 仍是 `USER_NULL`，写 `Settings.Secure` 抛
      `IllegalArgumentException: Call does not support special user #-10000`，`system_server` 崩溃、开机卡 logo 循环
      （#175，2026-12-13 真机 logcat 复现）；
    - 等级 50..255 线性映射到本机夜间显示的色温范围（运行时取 `ColorDisplayManager.getMaximum/MinimumColorTemperature`，
      即 `config_nightDisplayColorTemperatureMax/Min`；OS4.0.12.0 上是 4082K..2596K，AOSP 会把超出的值压到这个范围里）；
    - 和小米相机补丁一样只让 dex 过 apktool（不加新工具），jar 按原条目逐条重打包、只换打了补丁的 dex，再 zipalign；
      同一 apktool 版本构建结果逐字节一致，版本记在 framework.json 的 `miuiservices.tools`；
    - **色温（#139）**：色彩（生动 / 专业原色）不用补：小米 displayfeature HAL（#101）把它交给 MI-SF（display color setting 258 / 257），
      联想 HWC 照做（原生广色域 / 按内容选 sRGB、P3 的色彩管理），真机切换可见。色温要走小米的 `display.mistcservice` PCC，
      联想 vendor 没有，HAL 调用失败、屏幕不变。补丁在每次 `handleScreenSchemeChange` 之后（设置变化、开机、切换用户）
      按 `screen_color_level` 在 DisplayTransformManager 的独立层（0x7f）放对角矩阵：暖色 = 6000K、冷色 = 7000K 的普朗克白点
      相对 6500K（线性 sRGB，最大分量归一到 1），自然 = 去掉矩阵；和夜间显示（护眼）等其他层由 AOSP 相乘。
      “智能色温调节”要色温传感器（这台平板有没有、联想 vendor 是否提供未查），不处理。
      **自定义色温（#220）**：设置的色温卡片在 `ro.vendor.colorpick_adjust=true` 时多一个色盘（“自定义”），选中的颜色经
      `ScreenColorAlgorithm.encode`（Lab 色度按对数压缩）存成 `screen_color_level = 0xFFRRGGBB`。yupei 在 odm build.prop 里设了这个属性
      （标签 `vendor_displayfeature_prop`，联想没有），vendor 步骤加到 vendor build.prop，标成联想的 `vendor_display_prop`（appdomain、system_server 能读），
      和 #100 的刷新率开关共用一个函数。yupei 的 `ro.vendor.all_modes.colorpick_adjust`（所有色彩模式下都能调色温）**故意不加**：
      加了以后设置变化只经 `setScreenEffect(23, …)` 交给小米 HAL，不再调 `handleScreenSchemeChange`，补丁挂不上，色温改了屏幕不变；
      所以色温卡片和现在一样，只在原来能调的色彩模式下可用（真机：“生动”且关掉“智能色温调节”；“专业原色”下卡片是灰的，已选的颜色照样生效）。
      补丁对这类值由存下的颜色算白点：线性 sRGB、最大分量归一到 1 得 c，每个分量取 1 − 0.5 × (1 − c)²（#280）。小米设置的色盘把暖 / 冷两点标在 `FFD4B8` / `B8D4FF`（`ScreenColorBitMapView` 的 WARM_RGB / COOL_RGB），按这个公式分别是 diag(1, 0.94, 0.86) / diag(0.86, 0.94, 1)，和暖色 / 冷色预设（6000K / 7000K：1 : 0.954 : 0.883、0.900 : 0.937 : 1）差 0.04 以内；色盘中间附近变化很小，边缘最低 0.5。#220 的第一版直接用 c（下限 0.3），同一个暖色点是 diag(1, 0.66, 0.48)，比预设强得多，稍挪一点就偏很多。
      设置里“高级模式”的入口要 `support_display_expert_mode` 且关掉 `support_simplified_colormode`，后者会换掉整个色彩模式列表，没有做。
      真机（12/28，参考平板，#220 第一版公式）：选 `0xFFDC9996` 后 SurfaceFlinger `colorTransformMatrix` = diag(1, 0.445, 0.426)，与当时的公式一致（新公式是 diag(1, 0.846, 0.835)）；暖 / 冷 / 默认照旧；重启后保留。
      **高级模式 R / G / B（#226）**：yupei 设置的“色彩风格”是简化色彩模式（专业原色 / 生动），不加“高级模式”入口；但
      `com.xiaomi.misettings` 的高级模式页（`miui.intent.action.SCREEN_EXPERT`）还在，拖 R / G / B 滑块时直接调
      `setScreenEffect(26, 值, 通道 1..3)` 并存 `expert_data`，不切换 `screen_optimize_mode`；26 号效果交给小米 HAL，联想显示栈上不生效。
      补丁挂在 `setScreenEffectInternal(III)V` 开头（binder 调用、`setExpertScreenMode` 等都经过它）：26 号、通道 1..3 时记下数值，
      在 DisplayTransformManager 的独立层（0x7e）放 `diag(R, G, B) / 255`，和色温、夜间显示的矩阵由 AOSP 相乘；
      每次 `handleScreenSchemeChange` 之后（开机、切换用户）按 `expert_data` 重建。50..254 之外的值当 255（不变）；
      色相、饱和度、明度、对比度、伽马不处理。页面上的「恢复默认」只发一次 `setScreenEffect(26, 0, 9)`，之后把默认值直接写进
      `expert_data`、不再逐个通道调用，所以通道 9 时把三个通道记下的数值都设为 255（#228）；「撤销本次修改」逐个通道调用，不用特殊处理。
      只让 R / G / B 通道生效；设置里的入口没有做（见上一条）。
    - 三个补丁各自检查锚点（护眼：`updatePaperMode(ZZ)V`、`setScreenEyeCare(ZZ)V` / `setScreenEyeCareV4(ZZ)V` 的方法开头、
      `mBootCompleted` 字段及其赋值点；
      色温：`handleScreenSchemeChange(Z)V` 及其调用点、`mColorSchemeCTLevel` 字段；
      高级模式：`setScreenEffectInternal(III)V`、`getExpertData`、`mContext` 字段，以及 `handleScreenSchemeChange(Z)V` 的调用点）。
      方法和字段缺失或不唯一、调用点一个都没有时，只跳过那一个，其余照打（调用点有多处时每处都插同步，不算不唯一）；
      都跳过时 jar 原样保留。构建继续，原因写进 framework.json（`miuiservices.skipped`）；
    - 去掉按旧 dex 编译的 `framework/oat/*/miui-services.{odex,vdex,art}` 和 `miui-services.jar.prof`（否则 ART 校验和不符、
      改为解释/JIT），以及这些文件和 jar 的 `.fsv_meta`（为旧文件生成的 fs-verity 元数据；没有 `.fsv_meta` 的文件是普通文件，
      product 里的文件都没有）；
    - 真机（2026-12-04，519，贡献者第一版）：蓝光过滤滑块生效、纸质纹理保持、开机无 `VerifyError`。
  - **system_ext**：`lib64/libmiinputflinger.so` 打侧滑返回补丁（#141，`tools/tb/miuiinput.py`）。
    手指在 GestureStubLeft/Right 上按下后移动时，小米输入分发 `MiInputDispatcherStubImpl::checkPenetrateStateLocked`
    按位移判断：dy > 2·dx 就把事件流交给下面的应用（返回手势收到 ACTION_CANCEL），dx ≥ 20 px 且 2·dx ≥ dy 才认作手势；竖直判定没有最小距离。
    联想触摸屏在右边缘把横向坐标卡在最大值（原始 31999 / 0..32000），从右边缘开始的滑动头几帧横向不变、手指沿边缘抖 1–5 px，
    于是 dx = 0、dy = 1 就判成竖直滑动，大部分右侧返回被取消；左边缘不卡、正常（参考平板抓的 55 次右侧滑动里 44 次第一帧就被交给应用）。
    补丁把竖直判定改成 dy > max(2·dx, 20)，和横向判定的 20 px 对称；小于 20 px 的移动保持未决、下一帧再判，和原来一样。
    做法：函数里的 `fadd s1, s2, s2; fcmp s0, s1; b.le <横向判定>` 改成跳到可执行段末尾（到下一页前的零填充）新加的 6 条指令，
    段的 p_filesz/p_memsz 相应加长；按动态符号找函数、按指令序列找位置，找不到或不唯一就跳过（原因写进 framework.json 的 `miuiinput`）。
  - **product**：
    - mi_ext/product 合并进来，原因同上；
    - `build.prop`：`pagesize.max=4096`（联想内核是 4K 页），去掉 `lcd_density`，并入 mi_ext 的属性（并入的行也按上面改，同名键后者生效）、手写笔、skiagl。不再给 `ro.build.version.incremental` 加 `.DEV`：OS4.0.12.0 起 mi_ext 里的同名键一直把它覆盖掉，实际从未生效，参考平板上小米账号照常登录；查找设备卡住的原因是缺 IMTService（#89、#102），不靠把系统标成开发版绕过（#116）；
    - 机型身份：联想 odm 会把机型报成 `TB710FU`（system 的属性顺序是 odm 优先），小米框架就找不到 `device_features/TB710FU.xml`。所以把 `ro.product.property_source_order` 改成 product 优先，并写入 yupei odm 的身份（Xiaomi / yupei / 25097RP43C）。联想 odm 的 `*_for_attestation` 不动，要和设备出厂写入的身份一致；
    - 两个 NCM overlay 在 `work/overlay/` 下有就带上；
    - 小米相机拍照（#88）：6.6.000820.0 在 TB710FU 上使用标准 JPEG 拍照和单摄人像。普通和人像模式均实拍保存 4160×3120，前置人像预览和前摄拍照保存均正常，实机查看成片时未再出现原报告中的偏色。
      升级底包后可查看构建输出或 `framework.json` 的 `miuicamera.lenovo_stills`。值为 `false` 时拍照补丁已跳过，`miuicamera.primary_dex_sha256` 记录该版 APK 的主 dex 摘要。
    - **小米相机前摄（#48）**：小米相机只按小米的 vendor tag `com.xiaomi.cameraid.role.cameraIds` / `.cameraId` 建“角色 → 摄像头”表，
      联想 CamX 不发布这两个 tag（配置层也加不了），表里只有角色 -1，前摄（角色 1）解析成摄像头 -1，切前摄就“无法连接到相机”。
      HAL 本身正常：摄像头 0 = 后摄主摄 txd_ov13b10，1 = 前摄 lce_gc13a2（选前摄时内核有 `CAM_START_DEV Success for lce_gc13a2`）。
      `framework` 把官方 `priv-app/MiuiCamera/MiuiCamera.apk` 的 dex 交给 apktool 改两处（`tools/tb/miuicamera.py`，按日志字符串 / 未混淆的类名定位，
      定位不到或不唯一就停下）：① 角色表建好时补上缺的“角色 1 → 摄像头 1”“角色 0 → 摄像头 0”（HAL 自己发布了就不动，访问器不改）；
      ② `MIVILutSaver.testPermission()` 往小米的 persist 目录写测试文件，联想 persist 结构不同必然失败并弹“权限受限，请联系研发”，
      persist 又不能写，所以这一处当作通过。只有 dex 经过 apktool：小米的 APK 里有 119 对只差大小写的资源名（`res/-KN.xml` 和 `res/-kn.xml` 等），
      在 macOS 不区分大小写的磁盘上整包解开会丢一半，相机一打开就崩（真机踩过）。所以结果是原 APK 逐条复制、只换打了补丁的 dex，
      再 `zipalign`、用 AOSP 测试密钥（`tools/apksign/`）签名，并核对条目和原 APK 一样；去掉按原 dex 编译的 `oat/`。
      MiuiCamera 没有 `sharedUserId`，重签后仍作为 priv-app 运行。真机（2026-11-24）：前摄正常；请求的 77 项权限里只有平台签名权限
      `CONTROL_DEVICE_STATE` 没给（小米原来的签名也拿不到），小米自己的图库、安全中心、省电、媒体资产等权限都在。
      代价：签名变了，应用商店推送的小米相机更新会因签名不符装不上——相机要随本项目的刷机包升级（#50）。
      思路来自旧移植包的 `tb710fu_camfix_v1` 模块（它改的是另一个版本的 APK，这里不带它）。
    - **小米相机后置微距（#169）**：第二颗后摄是摄像头 2（kc_gc02m1，2MP 定焦微距），HAL 正常（Open Camera 等第三方相机按 AOSP 规则看不到，
      `vendor.camera.aux.packagelist` 是联想的名单）。小米相机能列出 0/1/2，但摄像头 2 同样没有角色（-1），微距开关也不显示。
      微距的路线小米相机本来就有：开关打开时，“不支持辅助摄像头”那条路按 `isSupportMacroMode` 打开独立微距角色 22（平板设备类的 `r6()` 已经为真）。
      补两处：③ 角色表补完 0/1 后调用新加的 `tb710fu.MiuiCameraRoles.macro()`：HAL 没发布角色 22 时，把它指向没有角色的那颗摄像头
      （不是主摄、前摄那颗；放进角色表所在的 dex，不增加该方法的寄存器）；④ 小米相机按 `ro.product.device` 反射加载的设备特性类
      `com.mi.device.Yupei`（类名混淆，按“每个字符异或同一个值”解出来定位）加 `y3()` = true（应用自己的注解叫 `isSupportProSAT`，
      基类里只有红米 K 系列为真；它控制微距开关在拍照、录像等模式里显示）。④ 依赖混淆名，和 #88 一样只对已核对的 6.6.000820.0 主 dex 打，
      否则跳过（`framework.json` 的 `miuicamera.macro_feature` 为 null）。真机（2026-12-22）：拍照、录像顶部菜单都有“微距模式”，
      打开即切到摄像头 2（拍照 1600×1200、录像 1280×720），关掉回主摄，前后摄切换正常。小米相机的变焦条仍只有 1X / 前摄（`f3/l` 写死），微距只从菜单进。
    - **小米相机美颜闪退（#213）**：小米相机按 vendor tag `com.xiaomi.camera.supportedfeatures.beautyVersion` 决定美颜版本，
      联想 CamX 不发布这个 tag，`j.n()` 返回 -1，`j.m()` 回退到 2（旧版）；`m0.O()` 于是加入旧美颜项类型 `"1"`，
      而这个版本的 FragmentBeauty（`fragment/P.initView`）已不再处理 `"1"`，点「美颜」或人像里的美颜直接抛
      `RuntimeException: unknown beauty type`（真机 logcat 复现：`unknown beauty type = 1`）。
      `framework` 对已验证的 6.6.000820.0 主 dex 打四处补丁（`tools/tb/miuicamera.py` 的 `patch_beauty_crash`）：
      ① `j.n()` 读不到 tag 时按现代版本 3 处理，`j.m()` 返回 3、`W1()` 为真，应用完整走现代美颜分支（项类型 `"2"`，
      滑杆参数进入 `updateBeauty`）；② `m0.r()` 的旧美颜项工厂返回类型 `"2"`，作为旧分支的兜底；
      ③ `P.initView()` 遇到仍不支持的类型时跳过该项而不是抛异常；④ 循环结束后一页都没有时，补一页现代美颜页（`x4.r`，
      项类型 `"2"` 用的那页）。④ 是为前摄（2027-01-02 真机复现）：拍照模式在前摄只加项类型 `"4"`（3D 美颜），它的页面要
      小米 HAL 在 vendor tag 里给的美颜 JSON（日志 `JSON is NULL unsupported! scene is 4`），联想 CamX 没有，③ 把它跳过后
      分页为空，`P.er()`、`P.getHeight()`（平板布局）等读当前页的地方抛 `IndexOutOfBoundsException`，前摄点美颜必崩。
      只在一页都没生成时补，已有分页的模式不会多一页；限制：`P.er()`/`ig()` 按项在列表里的位置取页，一个模式若有多项且全被跳过仍会越界（只覆盖前摄这种单项的情况）。四类改动的 smali 都在 `classes.dex` / `classes3.dex`，打包时都会换回。
      真机（2027-01-02，adb 装更新版）：后摄切前摄点美颜出现「美颜」滑杆、拖动后 `updateBeauty` 里 `ss` 跟着变、拍照保存成功，
      再切回后摄点美颜正常，全程无崩溃。真机（OS4.0.14.0，2026-12-27）：拍照、人像里点美颜面板都正常打开，滑杆值会出现在
      `updateBeauty` 日志（如 `ss: 85`），拍照成功。**限制**：小米自己的美颜算法在 vendor HAL 里，联想 HAL 不认
      `xiaomi.beauty.*` 等 vendor tag（日志仍有 `VTNF: xiaomi.beauty.beautyLevelApplied, Could not find tag`），
      用户实测成片**没有美颜效果**（2026-12-27）——补丁只修闪退和面板/参数链路，不提供美颜算法。后摄测光过激、
      默认白平衡/曝光偏暗属于联想 CamX 的 3A 调校差异，这个 APK 补丁同样不处理。
    - **去掉系统自带更新 `app/Updater`（#49）**：它把平板当成小米平板 8（yupei），会下载 yupei 的官方 OTA（带 SM8750 的底层固件和 vendor），
      在这台平板上要么校验失败，要么把不匹配的固件写进另一个槽。升级改走本项目。`system_ext/bin/miupdater`（只在
      `persist.sys.cota.partition` 被设置时，往 `opcust` / `opconfig` / `md1img_a` 写运营商定制包）没去掉：这几个分区 TB710FU 上都没有。
    - **设置“我的设备”显示联想的规格（#192）**：处理器、电池、后摄、屏幕尺寸、分辨率这几张卡片来自小米服务器
      （`port.sec.miui.com` 的 `/myDevClound/devInfoNew` 给 `BasicItems`，`/myDevClound/allparamInfo` 给前后摄像素），按系统里小米平板 8 的身份查，
      所以显示的是小米平板 8 的规格；内存由设置自己读。设置不自己联网，而是绑定 `system/priv-app/HTMLViewer` 的 `MiuiDeviceInfoService`
      （请求类型 0、1），由它的 `HttpUtils` 在 AsyncTask 里发请求、把响应原样交回；设置缓存 8 小时（或换语言）后再问。
      `framework` 给 HTMLViewer 的 dex 打补丁（`tools/tb/devicespecs.py`）：`HttpUtils$HttpAsynctask.doInBackground` 先问新加的
      `TbDeviceSpecs`，只对这两个路径返回联想规格的 JSON（和服务器同样的格式；系统语言是中文时中文，否则英文），其它请求照旧联网，
      结果仍从主线程的 `onPostExecute` 交回。HTMLViewer 原来就不是平台签名、没有 `sharedUserId`，和小米相机一样用 AOSP 测试密钥重签、
      去掉 `oat/`；设置调用它要的 `BIND_DEVICE_INFO_SERVICE` 是 signature|privileged，设置作为 priv-app 照样拿到。升级上来的平板，
      旧的小米规格缓存最多 8 小时后换成联想的。机型名 `ro.product.product.marketname` 换成联想 vendor 里的
      `ro.vendor.config.lgsi.market_name`（联想小新平板Pro GT），品牌、型号、设备名等身份仍是小米平板 8（小米账号、云服务按它们认设备）；
      “我的设备”里用户改过的设备名（`persist.sys.device_name`）不动。
  - 不再需要 `sepolicy_compat.cil`，以及 lwky 的分辨率、窗口规则、智能充电、机型伪装。
  - OS4.0.12.0（2026-11-03，和 4.0.5.0 同一个 Android 基线 `CP2A.260605.016`，只换了小米自己的增量）：`framework` 不用改代码。
    小米相机的混淆类名变了（角色表 `r6.1/e` → `s6.1/d`，persist 自检 `E1/Y0` → `F1/R0`），按日志字符串 / 未混淆类名定位仍各找到唯一一处；
    `app/Updater` 位置没变。真机（装着 Freedom，`flash --stage system`）进桌面正常，`verifiedbootstate=green`。
  - OS4.0.5.0 实测（3 分 36 秒）：和小米原镜像逐项比对，system 只有 `build.prop` 内容变了、新增 10 个条目；product 只有 `etc/build.prop` 变了，删掉 pangu（24 个条目）、新增 mi_ext 的 139 个条目。所有共有路径的元数据都不变，新增条目都有指定的元数据。
  - **人脸解锁（#126）**：yupei 的人脸是 vendor/odm 的 `mifaced` + 小米 TEE 里的 TA，联想固件上跑不了。小米没有 TEE 人脸的平板用的是
    **软件人脸 `com.miui.face`**（系统应用，平台证书签名、system uid，自己做比对）。`framework` 把它放进 product 的 `app/Biometric`，
    并把 `device_features/yupei.xml` 的 `support_tee_face_unlock` 改成 `false`（小米框架 `MiuiFaceManager` 就走不需要 TEE 的路径；
    不加 `android.hardware.biometrics.face` feature，设置走小米自己的录入流程）。真机（2026-12-09）：录入、锁屏解锁正常。
    - 设置按 `hasSystemFeature("android.hardware.biometrics.face")` 选录入接口（`isUseNewFaceApi`）：有这个 feature 就走 AOSP `FaceManager`
      → 联想高通 face HAL（缺 TA），录入失败。联想 1.5.04.495 的 vendor 没有声明它；2.5.02.089 的 vendor 带
      `/etc/permissions/android.hardware.biometrics.face.xml`，`vendor` 构建时删掉（`vendor.json` 的 `face_feature`，#157）。
    - 来源：红米平板 Pro（dizi）官方整包 `OS3.0.308.0.WNSCNXM` 的 `/product/app/Biometric/Biometric.apk`（1.45.2，未改动）。
      `tools/tb/face.py` 只下载 payload 里装着这个文件的 32 个操作（约 45 MB，每段按官方清单的 sha256 核对），在稀疏镜像里还原后
      用 `dump.erofs --cat` 取出（要 erofs-utils 1.8+）；不行再从本项目 Release `face-1.45.2` 下载同一个文件。最后都按 APK 的 sha256 核对，
      缓存在 `work/face/`。签名证书还要和这个小米版本 `framework-res.apk` 的平台证书一致。
    - 都取不到、或 `framework --no-face` 时，照旧清空人脸地区列表、关掉人脸开关，设置里不出现会闪退的入口（#118）。
    - 查过、走不通的路：红米平板 2 Pro（flute）HyperOS 3/4、小米平板 6S Pro（sheng）已改用 TEE 的 `mifaced`；联想 vendor 自带的
      高通 Face3D HAL（`android.hardware.biometrics.face@1.0-service.face`）要 `seccamdemo2` / `face3d` 两个 TA（联想固件里都没有）
      和深度 + 红外相机，原厂也没启用。
    - 小米人脸 App 不是 directBootAware：重启后要先输一次锁屏密码，人脸才可用。
  - 待真机：`device_features/yupei.xml` 里的 144Hz 等参数和这块屏是否相符。
- **#8（启动链）✅**：`tb710fu.py bootchain [--no-verity]`，详见 [boot-chain.md](boot-chain.md#新流程的启动链bootchain)。
- **#11（真机）**：逐项确认色彩风格、充电、手写笔、皮套、相机/视频、小米账号等功能；缺哪个 HAL 再按上面的办法从 yupei 加，并给它写最小 SELinux 策略。
