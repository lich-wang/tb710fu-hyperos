"""平板在哪个状态、怎么进 9008。两个平台用同一套办法：adb（包里的 platform-tools）看安卓，
pyusb + 包里的 libusb 看 9008 / 900E；平台差异只通过 Platform 拿路径。

进 9008 参照 ArmadaOS Freedom 安装器（Core/EdlEntry.cs）：先从安卓读出型号和芯片序列号，型号必须是 TB710FU；
发一次 `adb -s <序列号> reboot edl`（不要 root），然后等 9008 出现，9008 的 USB 描述里 SN: 要和安卓报的芯片序列号一致。
"""
import re, subprocess, time

MODEL = 'TB710FU'
# AndroidModelResolver（安装器）优先看的属性：澎湃 OS 的 ro.product.model 是小米的型号，这几个仍是联想的
MODEL_KEYS = ('ro.product.bootimage.model', 'ro.product.model_for_attestation', 'ro.product.device_for_attestation',
              'ro.product.vendor.model')
CODENAMES = {'topaz': 'TB710FU', 'topaz_prc_wifi': 'TB710FU', 'elden': 'TB322FC', 'elden_prc_wifi': 'TB322FC',
             'baldur': 'TB323FU', 'baldur_prc_wifi': 'TB323FU'}
ENTRY_TIMEOUT = 90


class State:
    """kind: none / android / unauthorized / offline / 9008 / 900e / several / usb-error"""

    def __init__(self, kind, adb_serial=None, model=None, soc_serial=None, usb_sn=None, detail=None):
        self.kind, self.adb_serial, self.model = kind, adb_serial, model
        self.soc_serial, self.usb_sn, self.detail = soc_serial, usb_sn, detail

    def __eq__(self, o):
        return isinstance(o, State) and vars(self) == vars(o)


class Device:
    def __init__(self, plat):
        self.p = plat
        self.adb_bin = plat.adb()
        self._props = {}                                    # adb serial -> (model, soc serial): read once
        self.usb_error = None

    # ---------------------------------------------------------------- adb
    def adb(self, *args, timeout=15):
        try:
            r = subprocess.run([self.adb_bin, *args], capture_output=True, text=True, timeout=timeout,
                               encoding='utf-8', errors='replace', **self.p.no_window_flags())
            return r.returncode, r.stdout, r.stderr
        except (OSError, subprocess.SubprocessError) as e:
            return -1, '', str(e)

    def adb_devices(self):
        rc, out, _ = self.adb('devices')
        if rc != 0:
            return []
        devs = []
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2:
                devs.append((parts[0], parts[1]))
        return devs

    def android_identity(self, serial):
        if serial in self._props:
            return self._props[serial]
        rc, out, _ = self.adb('-s', serial, 'shell', 'getprop')
        props = dict(re.findall(r'^\[([^\]]+)\]: \[([^\]]*)\]', out, re.M)) if rc == 0 else {}
        models = set()
        for k in MODEL_KEYS:
            v = props.get(k, '').strip()
            if v:
                models.add(CODENAMES.get(v.lower(), v.upper()))
        model = models.pop() if len(models) == 1 else ('冲突：' + '/'.join(sorted(models)) if models else None)
        rc, out, _ = self.adb('-s', serial, 'shell', 'cat', '/sys/devices/soc0/serial_number')
        soc = None
        if rc == 0 and out.strip().isdigit():
            soc = '%08X' % int(out.strip())                 # decimal in sysfs, 8 hex digits in the 9008 USB name
        if model and soc:
            self._props[serial] = (model, soc)
        return model, soc

    # ---------------------------------------------------------------- usb
    def usb_modes(self):
        """[(pid '9008'/'900e', SN from the product string or None)] of the connected Qualcomm devices, or None when
        USB cannot be inspected (the reason is kept in self.usb_error)."""
        try:
            import usb.core, usb.util
            import usb.backend.libusb1 as libusb1
            lib = self.p.libusb()
            be = libusb1.get_backend(find_library=lambda _n: lib)
            if be is None:
                self.usb_error = f'加载不了 libusb（{lib}）：先做环境检查'
                return None
            found = []
            for d in usb.core.find(find_all=True, idVendor=0x05c6, backend=be) or ():
                if d.idProduct not in (0x9008, 0x900e):
                    continue
                sn = None
                try:
                    m = re.search(r'SN:([0-9A-Fa-f]{8})', usb.util.get_string(d, d.iProduct) or '')
                    sn = m.group(1).upper() if m else None
                except Exception:
                    pass                                    # Windows without WinUSB: the name is not readable
                finally:
                    usb.util.dispose_resources(d)
                found.append(('%04x' % d.idProduct, sn))
            self.usb_error = None
            return found
        except Exception as e:
            self.usb_error = f'检查 USB 设备出错：{e}'
            return None

    # ---------------------------------------------------------------- state
    def probe(self):
        usb = self.usb_modes()
        devs = self.adb_devices()
        if usb is None:
            if devs:                                        # adb still works: show Android, USB is checked again later
                usb = []
            else:
                return State('usb-error', detail=self.usb_error)
        if len(usb) + len(devs) > 1:
            return State('several', detail=f'{len(usb)} 个 9008/900E、{len(devs)} 个 adb 设备')
        if usb:
            pid, sn = usb[0]
            return State(pid, usb_sn=sn)
        if devs:
            serial, st = devs[0]
            if st == 'unauthorized':
                return State('unauthorized', adb_serial=serial)
            if st != 'device':
                return State('offline', adb_serial=serial, detail=st)
            model, soc = self.android_identity(serial)
            return State('android', adb_serial=serial, model=model, soc_serial=soc)
        return State('none')

    def reboot_edl(self, st, on_tick=None):
        """Android -> 9008 the installer's way. Returns (True, State, None), or (False, reason, refused USB serial)."""
        if st.model != MODEL:
            return False, f'安卓报的型号是 {st.model or "认不出"}，不是 {MODEL}：不让它进 9008', None
        rc, out, err = self.adb('-s', st.adb_serial, 'reboot', 'edl', timeout=10)
        if rc != 0:
            return False, f'adb reboot edl 失败（{rc}）：{(err or out).strip()}', None
        self._props.pop(st.adb_serial, None)
        end = time.monotonic() + ENTRY_TIMEOUT
        usb_failed_since = None
        while time.monotonic() < end:
            usb = self.usb_modes()
            if usb is None:
                usb_failed_since = usb_failed_since or time.monotonic()
                if time.monotonic() - usb_failed_since > 10:
                    return False, self.usb_error, None
                time.sleep(0.5)
                continue
            usb_failed_since = None
            if len(usb) > 1:
                return False, '同时接了不止一台 9008 / 900E 设备：只接这一台平板', None
            if usb:
                pid, sn = usb[0]
                if pid == '900e':
                    return False, '平板进了 900E（崩溃转储模式），不是 9008', None
                if sn and st.soc_serial and sn != st.soc_serial:
                    return False, f'出现的 9008 设备序列号 {sn} 和刚才的安卓（{st.soc_serial}）不是同一台', sn
                return True, State('9008', usb_sn=sn), None
            if on_tick:
                on_tick(int(end - time.monotonic()))
            time.sleep(0.5)
        return False, f'{ENTRY_TIMEOUT} 秒内没有出现 9008 设备（这个系统可能不允许 adb reboot edl）', None

    def stop_adb(self):
        self.adb('kill-server', timeout=10)
