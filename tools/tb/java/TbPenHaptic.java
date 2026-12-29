package com.android.server.input;

import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothProfile;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.IBinder;
import android.os.Parcel;
import android.os.ServiceManager;
import android.os.SystemClock;
import android.os.UEventObserver;
import android.provider.Settings;
import android.util.Slog;
import android.view.KeyEvent;

import java.util.ArrayDeque;
import java.util.Arrays;
import java.util.HashSet;
import java.util.UUID;

/**
 * Writing haptics of the Lenovo Tab Pen Pro / Pro 2 (#247, tools/tb/penhaptic.py).
 *
 * The pen has its own motor and plays a waveform it is told over Bluetooth LE GATT; the Lenovo stock system
 * (com.zui.server.input.styluspen.pen.bluetooth.haptic.ZuiPenHapticPolicy / ZuiPenHapticService / ZuiPenHapticUtils
 * in the 1.5.04.495 services.jar) does this:
 *   connected Pro pen (by Bluetooth name): connectGatt, then the touch HAL setHaptics(1)
 *     (vendor.lenovo.hardware.touchscreen.ITouchscreen, transaction 14), switch characteristic 0x0e = {1},
 *     the touch mode from the touch driver's uevent ("0700" + TOUCH_INFORMATION) to fe41;
 *   pen hovering in (and close enough) over an app: continuous characteristic 0x06 = {waveform, level, friction, x}
 *     (waveform 32 ball pen, 37 the same without the pen's sound; level 0..5; friction 1; x = 1 for the Pro 2),
 *   pen hovering out: 0x06 = {0, 0, 0, 0}.
 * The pen then plays the friction waveform by itself while it writes.
 *
 * Here the trigger is the start of a stylus gesture and the touch chip's KEY 249 (sent while the pen is near but the
 * panel cannot sense it, i.e. at 144 Hz, before penrate.py switches to 120 Hz; not while writing at 60 / 120 Hz),
 * from InputManagerService on the input reader thread; 10 s without either stops the waveform (the pen only plays
 * it while it writes, so stopping late after the pen is lifted costs nothing; same timeout as the refresh rate cap). Known limit: one stroke
 * longer than 10 s without lifting the pen loses the haptics for its rest (no event renews it at 60 / 120 Hz); the
 * next stroke starts them again. Settings changes (switching off too) apply at the next pen event.
 * Lenovo only does it in apps on a list (pen_haptic_packages); this version does it everywhere. The same
 * Settings.Global keys as Lenovo: pen_haptic_feedback (1 on / 0 off, default 1), pen_haptic_level (0..5, default 5),
 * pen_haptic_sound (default 1), pen_haptic_brush (32..36, default 32).
 *
 * All Bluetooth work runs on the "TbPenHaptic" thread, every task inside try/catch (an exception there would take
 * system_server down); the input thread only reads two volatile fields and posts.
 */
public final class TbPenHaptic {
    private static final String TAG = "TbPenHaptic";

    static final UUID HAPTIC_SERVICE = UUID.fromString("00000000-000f-11e1-9ab4-0002a5d5c51b");
    static final UUID CHAR_CONTINUOUS = UUID.fromString("00000006-000f-11e1-9ab4-0002a5d5c51b");
    static final UUID CHAR_SWITCH = UUID.fromString("0000000e-000f-11e1-9ab4-0002a5d5c51b");
    static final UUID SENSOR_SERVICE = UUID.fromString("0000fe40-cc7a-482a-984a-7f2ed5b3e512");
    static final UUID CHAR_SENSOR = UUID.fromString("0000fe41-cc7a-482a-984a-7f2ed5b3e512");
    static final String TOUCH_HAL = "vendor.lenovo.hardware.touchscreen.ITouchscreen";
    static final int TOUCH_SET_HAPTICS = 14;
    static final long IDLE_MS = 10000;
    static final int WRITE_TRIES = 5;
    static final int DISCOVER_TRIES = 3;
    static final byte[] STOP = {0, 0, 0, 0};

    private static volatile TbPenHaptic sInstance;
    private static final Object sLock = new Object();

    private final Context mContext;
    private final Handler mHandler;
    private final Runnable mArm = safe("arm", this::arm);
    private final Runnable mStop = safe("stop", this::stop);
    /** Pending GATT writes: {service UUID, characteristic UUID, value, tries (int[1])}. */
    private final ArrayDeque<Object[]> mQueue = new ArrayDeque<>();
    private final HashSet<String> mUnsupported = new HashSet<>();
    private BluetoothGatt mGatt;
    private BluetoothDevice mDevice;
    private Runnable mReconnect;
    private String mReconnectAddress;
    private Object[] mInFlight;
    private int mDiscoverTries;
    private String mAddress;
    private boolean mPro2;
    private boolean mReady;
    /** Continuous characteristic: what we want on the pen, and what the pen confirmed (null = not known). */
    private byte[] mWantCon;
    private byte[] mSentCon;
    private String mTouchMode;
    // guarded by sLock (written on the input thread, read by stop() on the helper thread)
    private boolean mInUse;
    private long mLastEvent;
    private long mLastPost;

    private TbPenHaptic(Context context) {
        mContext = context;
        HandlerThread t = new HandlerThread(TAG);
        t.start();
        mHandler = new Handler(t.getLooper());
        mHandler.post(safe("init", this::init));
    }

    /** Every task on the helper thread: an uncaught exception would restart system_server. */
    private static Runnable safe(String what, Runnable r) {
        return () -> {
            try {
                r.run();
            } catch (Throwable e) {
                Slog.w(TAG, what, e);
            }
        };
    }

    private void post(String what, Runnable r) {
        mHandler.post(safe(what, r));
    }

    private static TbPenHaptic get(Context context) {
        TbPenHaptic h = sInstance;
        if (h == null && context != null) {
            synchronized (sLock) {
                if (sInstance == null) {
                    sInstance = new TbPenHaptic(context);
                }
                h = sInstance;
            }
        }
        return h;
    }

    /** InputManagerService.interceptKeyBeforeQueueing: KEY 249 without a key code = the pen is near. */
    public static void onKey(Context context, KeyEvent event) {
        if (event.getScanCode() == 249 && event.getKeyCode() == 0 && event.getAction() == KeyEvent.ACTION_DOWN) {
            onPen(context);
        }
    }

    /** InputManagerService.notifyStylusGestureStarted and onKey. Never blocks: an uncontended lock and two posts. */
    public static void onPen(Context context) {
        try {
            TbPenHaptic h = get(context);
            if (h == null) {
                return;
            }
            long now = SystemClock.uptimeMillis();
            synchronized (sLock) {
                h.mLastEvent = now;         // stop() re-checks this, so a throttled event still keeps it going
                if (h.mInUse && now - h.mLastPost < 100) {
                    return;
                }
                h.mLastPost = now;
                h.mInUse = true;
            }
            h.mHandler.removeCallbacks(h.mStop);
            h.mHandler.post(h.mArm);
            h.mHandler.postDelayed(h.mStop, IDLE_MS);
        } catch (Throwable e) {
            Slog.w(TAG, "onPen", e);
        }
    }

    private boolean inUse() {
        synchronized (sLock) {
            return mInUse;
        }
    }

    private void init() {
        IntentFilter f = new IntentFilter();
        f.addAction(BluetoothDevice.ACTION_ACL_CONNECTED);
        f.addAction(BluetoothDevice.ACTION_ACL_DISCONNECTED);
        f.addAction(BluetoothAdapter.ACTION_STATE_CHANGED);
        mContext.registerReceiver(new BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent intent) {
                safe("receiver", () -> {
                    String action = intent.getAction();
                    if (BluetoothAdapter.ACTION_STATE_CHANGED.equals(action)) {
                        if (intent.getIntExtra(BluetoothAdapter.EXTRA_STATE, -1) != BluetoothAdapter.STATE_ON) {
                            release("Bluetooth off");     // the GATT client does not survive Bluetooth off
                        }
                        return;
                    }
                    BluetoothDevice d = intent.getParcelableExtra(BluetoothDevice.EXTRA_DEVICE, BluetoothDevice.class);
                    if (BluetoothDevice.ACTION_ACL_CONNECTED.equals(action)) {
                        connect(d);
                    } else if (d != null) {
                        if (d.getAddress().equals(mReconnectAddress)) {
                            cancelReconnect();      // the pen went away before the delayed reconnect ran
                        }
                        if (d.getAddress().equals(mAddress)) {
                            release("ACL disconnected");
                        }
                    }
                }).run();
            }
        }, f, null, mHandler);
        new UEventObserver() {
            @Override
            public void onUEvent(UEventObserver.UEvent event) {
                if ("TP".equals(event.get("TYPE"))) {
                    String mode = event.get("TOUCH_INFORMATION");
                    post("touch mode", () -> {
                        mTouchMode = mode;
                        Slog.d(TAG, "touch mode " + mode);
                        sendTouchMode();
                    });
                }
            }
        }.startObserving("UEVENT_TO=PEN_FRAMEWORK");
        // the pen may have connected before system_server saw the first pen event
        try {
            BluetoothAdapter a = mContext.getSystemService(BluetoothManager.class).getAdapter();
            if (a != null && a.isEnabled()) {
                for (BluetoothDevice d : a.getBondedDevices()) {
                    if (isConnected(d)) {
                        connect(d);
                    }
                }
            }
        } catch (Throwable e) {
            Slog.w(TAG, "bonded devices", e);
        }
    }

    /** BluetoothDevice.isConnected() is a system API (not in the public android.jar). */
    private static boolean isConnected(BluetoothDevice d) {
        try {
            return (Boolean) BluetoothDevice.class.getMethod("isConnected").invoke(d);
        } catch (Throwable e) {
            return false;
        }
    }

    private static boolean isProPen(String name) {
        return name != null && name.startsWith("Lenovo Tab Pen Pro");
    }

    private void connect(BluetoothDevice d) {
        if (d == null || mGatt != null || mUnsupported.contains(d.getAddress())) {
            return;
        }
        String name;
        try {
            name = d.getName();
        } catch (Throwable e) {
            return;
        }
        if (!isProPen(name)) {
            return;
        }
        cancelReconnect();
        mDevice = d;
        mAddress = d.getAddress();
        mPro2 = name.equals("Lenovo Tab Pen Pro 2");
        mDiscoverTries = 0;
        Slog.i(TAG, "connect " + name);
        mGatt = d.connectGatt(mContext, true, new BluetoothGattCallback() {
            @Override
            public void onConnectionStateChange(BluetoothGatt g, int status, int state) {
                post("state", () -> {
                    if (g != mGatt) {
                        return;
                    }
                    Slog.d(TAG, "gatt state " + state + " status " + status);
                    if (state == BluetoothProfile.STATE_CONNECTED) {
                        g.discoverServices();
                    } else if (state == BluetoothProfile.STATE_DISCONNECTED) {
                        unready();
                        if (status != BluetoothGatt.GATT_SUCCESS) {
                            // a GATT error while the pen's HID link may stay up (no new ACL broadcast): start over
                            BluetoothDevice dev = mDevice;
                            release("GATT error " + status);
                            scheduleReconnect(dev);
                        }
                    }
                });
            }

            @Override
            public void onServicesDiscovered(BluetoothGatt g, int status) {
                post("services", () -> {
                    if (g == mGatt) {
                        ready(g, status);
                    }
                });
            }

            @Override
            public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic c, int status) {
                post("written", () -> {
                    if (g == mGatt) {
                        written(status == BluetoothGatt.GATT_SUCCESS, "status " + status);
                    }
                });
            }
        }, BluetoothDevice.TRANSPORT_LE, BluetoothDevice.PHY_LE_1M_MASK, mHandler);
    }

    /** Reconnect once, 2 s later, only if the pen is still connected and nothing else took the slot meanwhile. */
    private void scheduleReconnect(BluetoothDevice d) {
        cancelReconnect();
        if (d == null) {
            return;
        }
        mReconnectAddress = d.getAddress();
        mReconnect = safe("reconnect", () -> {
            mReconnect = null;
            mReconnectAddress = null;
            if (mGatt == null && isConnected(d)) {
                connect(d);
            }
        });
        mHandler.postDelayed(mReconnect, 2000);
    }

    private void cancelReconnect() {
        if (mReconnect != null) {
            mHandler.removeCallbacks(mReconnect);
            mReconnect = null;
        }
        mReconnectAddress = null;
    }

    private void ready(BluetoothGatt g, int status) {
        if (status != BluetoothGatt.GATT_SUCCESS) {
            if (++mDiscoverTries < DISCOVER_TRIES) {
                Slog.w(TAG, "service discovery status " + status + ", retrying");
                mHandler.postDelayed(safe("discover", () -> {
                    if (g == mGatt && !mReady) {
                        g.discoverServices();
                    }
                }), 1000);
            } else {
                BluetoothDevice dev = mDevice;
                release("service discovery failed (" + status + ")");
                scheduleReconnect(dev);
            }
            return;
        }
        BluetoothGattService s = g.getService(HAPTIC_SERVICE);
        if (s == null || s.getCharacteristic(CHAR_CONTINUOUS) == null) {
            // a pen without the haptic service: leave it alone until reboot instead of reconnecting forever
            mUnsupported.add(mAddress);
            release("no haptic service");
            return;
        }
        mReady = true;
        mSentCon = null;
        boolean tp = setTouchHaptics(1);
        Slog.i(TAG, "ready, touch haptics " + tp);
        // Lenovo always switches the pen's haptics on at connect; pen_haptic_feedback only decides arm()
        write(HAPTIC_SERVICE, CHAR_SWITCH, new byte[] {1});
        sendTouchMode();
        if (inUse()) {
            arm();
        }
    }

    private void unready() {
        mReady = false;
        mInFlight = null;
        mQueue.clear();
        mWantCon = null;
        mSentCon = null;
    }

    private void release(String why) {
        cancelReconnect();
        if (mGatt == null) {
            return;
        }
        Slog.i(TAG, "release: " + why);
        mGatt.disconnect();
        mGatt.close();
        mGatt = null;
        mDevice = null;
        mAddress = null;
        unready();
        setTouchHaptics(0);
    }

    private int global(String key, int def) {
        return Settings.Global.getInt(mContext.getContentResolver(), key, def);
    }

    /** On every pen event (at most every 100 ms): the waveform for the current settings, written only when changed. */
    private void arm() {
        if (!mReady || !inUse()) {
            return;
        }
        if (global("pen_haptic_feedback", 1) != 1) {
            mWantCon = STOP;            // switched off while writing: stop now, not 10 s later
        } else {
            int level = Math.max(0, Math.min(5, global("pen_haptic_level", 5)));
            int brush = global("pen_haptic_brush", 32);
            if (brush < 32 || brush > 36) {
                brush = 32;
            }
            if (global("pen_haptic_sound", 1) != 1) {
                brush += 5;             // the same waveform without the pen's sound (Lenovo getNoSoundHapticId)
            }
            mWantCon = new byte[] {(byte) brush, (byte) level, 1, (byte) (mPro2 ? 1 : 0)};
        }
        syncCon();
    }

    /** 10 s after the last pen event (re-checked under the lock, an event may have come after this was posted). */
    private void stop() {
        synchronized (sLock) {
            long since = SystemClock.uptimeMillis() - mLastEvent;
            if (since < IDLE_MS) {
                mHandler.postDelayed(mStop, IDLE_MS - since);
                return;
            }
            mInUse = false;
        }
        if (mReady && mWantCon != null) {
            mWantCon = STOP;
            syncCon();
        }
    }

    /** Write the wanted continuous value unless the pen already confirmed it or a continuous write is pending. */
    private void syncCon() {
        if (!mReady || mWantCon == null || Arrays.equals(mWantCon, mSentCon)) {
            return;
        }
        if (mInFlight != null && CHAR_CONTINUOUS.equals(mInFlight[1])) {
            return;                     // written() calls syncCon() again
        }
        for (Object[] w : mQueue) {
            if (CHAR_CONTINUOUS.equals(w[1])) {
                w[2] = mWantCon;        // still queued: send the newest value instead
                return;
            }
        }
        write(HAPTIC_SERVICE, CHAR_CONTINUOUS, mWantCon);
    }

    private void sendTouchMode() {
        if (mReady && mTouchMode != null) {
            write(SENSOR_SERVICE, CHAR_SENSOR, ("0700" + mTouchMode).getBytes());
        }
    }

    private void write(UUID service, UUID ch, byte[] value) {
        mQueue.add(new Object[] {service, ch, value, new int[1]});
        pump();
    }

    /** One GATT write at a time; a failed one (to start or in the callback) is tried again, WRITE_TRIES in all. */
    private void pump() {
        while (mInFlight == null && mReady && mGatt != null && !mQueue.isEmpty()) {
            Object[] w = mQueue.poll();
            BluetoothGattService s = mGatt.getService((UUID) w[0]);
            BluetoothGattCharacteristic c = s == null ? null : s.getCharacteristic((UUID) w[1]);
            if (c == null) {
                Slog.w(TAG, "no characteristic " + w[1]);
                continue;
            }
            int r = mGatt.writeCharacteristic(c, (byte[]) w[2], c.getWriteType());
            Slog.d(TAG, "write " + w[1] + " " + Arrays.toString((byte[]) w[2]) + " -> " + r);
            mInFlight = w;
            if (r != 0) {               // not BluetoothStatusCodes.SUCCESS: no callback will come
                written(false, "start " + r);
                return;
            }
        }
    }

    private void written(boolean ok, String why) {
        Object[] w = mInFlight;
        mInFlight = null;
        if (w == null) {
            return;
        }
        boolean con = CHAR_CONTINUOUS.equals(w[1]);
        if (ok) {
            if (con) {
                mSentCon = (byte[]) w[2];
            }
        } else if (++((int[]) w[3])[0] < WRITE_TRIES) {
            Slog.w(TAG, "write " + w[1] + " failed (" + why + "), retrying");
            mQueue.addFirst(w);
            mHandler.postDelayed(safe("retry", this::pump), 200);
            return;
        } else {
            Slog.w(TAG, "giving up on " + w[1] + " (" + why + ")");
            if (con) {
                mSentCon = null;        // not known: the next arm() / stop() writes again
            }
        }
        if (con) {
            syncCon();
        }
        pump();
    }

    /** Lenovo touch HAL ITouchscreen.setHaptics(int) -> boolean (stable AIDL, transaction 14). */
    private static boolean setTouchHaptics(int on) {
        IBinder b = ServiceManager.checkService(TOUCH_HAL + "/default");
        if (b == null) {
            Slog.w(TAG, "no " + TOUCH_HAL);
            return false;
        }
        Parcel data = Parcel.obtain();
        Parcel reply = Parcel.obtain();
        try {
            data.writeInterfaceToken(TOUCH_HAL);
            data.writeInt(on);
            b.transact(TOUCH_SET_HAPTICS, data, reply, 0);
            reply.readException();
            return reply.readBoolean();
        } catch (Throwable e) {
            Slog.w(TAG, "setHaptics " + on, e);
            return false;
        } finally {
            data.recycle();
            reply.recycle();
        }
    }
}
