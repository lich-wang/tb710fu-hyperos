.class public final Lcom/android/server/input/TbPenHaptic;
.super Ljava/lang/Object;
.source "TbPenHaptic.java"


# static fields
.field static final CHAR_CONTINUOUS:Ljava/util/UUID;

.field static final CHAR_SENSOR:Ljava/util/UUID;

.field static final CHAR_SWITCH:Ljava/util/UUID;

.field static final HAPTIC_SERVICE:Ljava/util/UUID;

.field static final IDLE_MS:J = 0x2710L

.field static final SENSOR_SERVICE:Ljava/util/UUID;

.field private static final TAG:Ljava/lang/String; = "TbPenHaptic"

.field static final TOUCH_HAL:Ljava/lang/String; = "vendor.lenovo.hardware.touchscreen.ITouchscreen"

.field static final TOUCH_SET_HAPTICS:I = 0xe

.field static final WRITE_TRIES:I = 0x5

.field private static volatile sInstance:Lcom/android/server/input/TbPenHaptic;

.field private static final sLock:Ljava/lang/Object;


# instance fields
.field private mAddress:Ljava/lang/String;

.field private final mArm:Ljava/lang/Runnable;

.field private mArmed:Z

.field private final mContext:Landroid/content/Context;

.field private mDevice:Landroid/bluetooth/BluetoothDevice;

.field private mGatt:Landroid/bluetooth/BluetoothGatt;

.field private final mHandler:Landroid/os/Handler;

.field private volatile mInUse:Z

.field private volatile mLastPost:J

.field private mPro2:Z

.field private final mQueue:Ljava/util/ArrayDeque;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/ArrayDeque<",
            "[",
            "Ljava/lang/Object;",
            ">;"
        }
    .end annotation
.end field

.field private mReady:Z

.field private final mStop:Ljava/lang/Runnable;

.field private mTouchMode:Ljava/lang/String;

.field private mTries:I

.field private mWriting:Z


# direct methods
.method public static synthetic $r8$lambda$EJOlPCmy2UEK5UlCt3Nvc_htv_c(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->init()V

    return-void
.end method

.method public static synthetic $r8$lambda$OcKvlENuuIuAI-4GDKhY_ECeiok(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->pump()V

    return-void
.end method

.method public static synthetic $r8$lambda$qGrevXIbLI8lahL8lz-Oh-dDYXI(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->stop()V

    return-void
.end method

.method public static synthetic $r8$lambda$vLTowkPIUR8LdeyYyasX7CusH8Y(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->arm()V

    return-void
.end method

.method static bridge synthetic -$$Nest$fgetmAddress(Lcom/android/server/input/TbPenHaptic;)Ljava/lang/String;
    .locals 0

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mAddress:Ljava/lang/String;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetmDevice(Lcom/android/server/input/TbPenHaptic;)Landroid/bluetooth/BluetoothDevice;
    .locals 0

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mDevice:Landroid/bluetooth/BluetoothDevice;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetmGatt(Lcom/android/server/input/TbPenHaptic;)Landroid/bluetooth/BluetoothGatt;
    .locals 0

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetmHandler(Lcom/android/server/input/TbPenHaptic;)Landroid/os/Handler;
    .locals 0

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fgetmQueue(Lcom/android/server/input/TbPenHaptic;)Ljava/util/ArrayDeque;
    .locals 0

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fputmArmed(Lcom/android/server/input/TbPenHaptic;Z)V
    .locals 0

    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mArmed:Z

    return-void
.end method

.method static bridge synthetic -$$Nest$fputmReady(Lcom/android/server/input/TbPenHaptic;Z)V
    .locals 0

    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    return-void
.end method

.method static bridge synthetic -$$Nest$fputmTouchMode(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V
    .locals 0

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mTouchMode:Ljava/lang/String;

    return-void
.end method

.method static bridge synthetic -$$Nest$fputmWriting(Lcom/android/server/input/TbPenHaptic;Z)V
    .locals 0

    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mWriting:Z

    return-void
.end method

.method static bridge synthetic -$$Nest$mconnect(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->connect(Landroid/bluetooth/BluetoothDevice;)V

    return-void
.end method

.method static bridge synthetic -$$Nest$mpost(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;Ljava/lang/Runnable;)V
    .locals 0

    invoke-direct {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic;->post(Ljava/lang/String;Ljava/lang/Runnable;)V

    return-void
.end method

.method static bridge synthetic -$$Nest$mpump(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->pump()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mready(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothGatt;I)V
    .locals 0

    invoke-direct {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic;->ready(Landroid/bluetooth/BluetoothGatt;I)V

    return-void
.end method

.method static bridge synthetic -$$Nest$mrelease(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->release(Ljava/lang/String;)V

    return-void
.end method

.method static bridge synthetic -$$Nest$msendTouchMode(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->sendTouchMode()V

    return-void
.end method

.method static bridge synthetic -$$Nest$smsafe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;
    .locals 0

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    return-object p0
.end method

.method static constructor <clinit>()V
    .locals 1

    .line 57
    const-string v0, "00000000-000f-11e1-9ab4-0002a5d5c51b"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    .line 58
    const-string v0, "00000006-000f-11e1-9ab4-0002a5d5c51b"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    .line 59
    const-string v0, "0000000e-000f-11e1-9ab4-0002a5d5c51b"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->CHAR_SWITCH:Ljava/util/UUID;

    .line 60
    const-string v0, "0000fe40-cc7a-482a-984a-7f2ed5b3e512"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->SENSOR_SERVICE:Ljava/util/UUID;

    .line 61
    const-string v0, "0000fe41-cc7a-482a-984a-7f2ed5b3e512"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->CHAR_SENSOR:Ljava/util/UUID;

    .line 68
    new-instance v0, Ljava/lang/Object;

    invoke-direct {v0}, Ljava/lang/Object;-><init>()V

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    return-void
.end method

.method private constructor <init>(Landroid/content/Context;)V
    .locals 2

    .line 87
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    .line 72
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda2;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda2;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string v1, "arm"

    invoke-static {v1, v0}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object v0

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mArm:Ljava/lang/Runnable;

    .line 73
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda3;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda3;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string v1, "stop"

    invoke-static {v1, v0}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object v0

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    .line 74
    new-instance v0, Ljava/util/ArrayDeque;

    invoke-direct {v0}, Ljava/util/ArrayDeque;-><init>()V

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    .line 88
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    .line 89
    new-instance p1, Landroid/os/HandlerThread;

    const-string v0, "TbPenHaptic"

    invoke-direct {p1, v0}, Landroid/os/HandlerThread;-><init>(Ljava/lang/String;)V

    .line 90
    invoke-virtual {p1}, Landroid/os/HandlerThread;->start()V

    .line 91
    new-instance v0, Landroid/os/Handler;

    invoke-virtual {p1}, Landroid/os/HandlerThread;->getLooper()Landroid/os/Looper;

    move-result-object p1

    invoke-direct {v0, p1}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    .line 92
    new-instance p1, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda4;

    invoke-direct {p1, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda4;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string p0, "init"

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    invoke-virtual {v0, p0}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method private arm()V
    .locals 8

    .line 317
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_5

    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mArmed:Z

    if-nez v0, :cond_5

    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    if-nez v0, :cond_0

    goto :goto_1

    .line 320
    :cond_0
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->enabled()Z

    move-result v0

    if-nez v0, :cond_1

    goto :goto_1

    .line 323
    :cond_1
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    .line 324
    invoke-virtual {v0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v0

    const-string v1, "pen_haptic_level"

    const/4 v2, 0x5

    invoke-static {v0, v1, v2}, Landroid/provider/Settings$Global;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v0

    .line 323
    invoke-static {v2, v0}, Ljava/lang/Math;->min(II)I

    move-result v0

    const/4 v1, 0x0

    invoke-static {v1, v0}, Ljava/lang/Math;->max(II)I

    move-result v0

    .line 325
    iget-object v2, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    invoke-virtual {v2}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v2

    const-string v3, "pen_haptic_brush"

    const/16 v4, 0x20

    invoke-static {v2, v3, v4}, Landroid/provider/Settings$Global;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v2

    if-lt v2, v4, :cond_3

    const/16 v3, 0x24

    if-le v2, v3, :cond_2

    goto :goto_0

    :cond_2
    move v4, v2

    .line 329
    :cond_3
    :goto_0
    iget-object v2, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    invoke-virtual {v2}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v2

    const-string v3, "pen_haptic_sound"

    const/4 v5, 0x1

    invoke-static {v2, v3, v5}, Landroid/provider/Settings$Global;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result v2

    if-eq v2, v5, :cond_4

    add-int/lit8 v4, v4, 0x5

    .line 332
    :cond_4
    iput-boolean v5, p0, Lcom/android/server/input/TbPenHaptic;->mArmed:Z

    .line 333
    sget-object v2, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    sget-object v3, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    int-to-byte v4, v4

    int-to-byte v0, v0

    iget-boolean v6, p0, Lcom/android/server/input/TbPenHaptic;->mPro2:Z

    int-to-byte v6, v6

    const/4 v7, 0x4

    new-array v7, v7, [B

    aput-byte v4, v7, v1

    aput-byte v0, v7, v5

    const/4 v0, 0x2

    aput-byte v5, v7, v0

    const/4 v0, 0x3

    aput-byte v6, v7, v0

    invoke-direct {p0, v2, v3, v7}, Lcom/android/server/input/TbPenHaptic;->write(Ljava/util/UUID;Ljava/util/UUID;[B)V

    :cond_5
    :goto_1
    return-void
.end method

.method private connect(Landroid/bluetooth/BluetoothDevice;)V
    .locals 9

    if-eqz p1, :cond_2

    .line 210
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-eqz v0, :cond_0

    goto :goto_0

    .line 215
    :cond_0
    :try_start_0
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getName()Ljava/lang/String;

    move-result-object v0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 219
    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->isProPen(Ljava/lang/String;)Z

    move-result v1

    if-nez v1, :cond_1

    goto :goto_0

    .line 222
    :cond_1
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mDevice:Landroid/bluetooth/BluetoothDevice;

    .line 223
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getAddress()Ljava/lang/String;

    move-result-object v1

    iput-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mAddress:Ljava/lang/String;

    .line 224
    const-string v1, "Lenovo Tab Pen Pro 2"

    invoke-virtual {v0, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    iput-boolean v1, p0, Lcom/android/server/input/TbPenHaptic;->mPro2:Z

    .line 225
    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "connect "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    const-string v1, "TbPenHaptic"

    invoke-static {v1, v0}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 226
    iget-object v3, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    new-instance v5, Lcom/android/server/input/TbPenHaptic$3;

    invoke-direct {v5, p0}, Lcom/android/server/input/TbPenHaptic$3;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const/4 v7, 0x1

    iget-object v8, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    const/4 v4, 0x1

    const/4 v6, 0x2

    move-object v2, p1

    invoke-virtual/range {v2 .. v8}, Landroid/bluetooth/BluetoothDevice;->connectGatt(Landroid/content/Context;ZLandroid/bluetooth/BluetoothGattCallback;IILandroid/os/Handler;)Landroid/bluetooth/BluetoothGatt;

    move-result-object p1

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    :catchall_0
    :cond_2
    :goto_0
    return-void
.end method

.method private enabled()Z
    .locals 2

    .line 313
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p0

    const-string v0, "pen_haptic_feedback"

    const/4 v1, 0x1

    invoke-static {p0, v0, v1}, Landroid/provider/Settings$Global;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result p0

    if-ne p0, v1, :cond_0

    return v1

    :cond_0
    const/4 p0, 0x0

    return p0
.end method

.method private static get(Landroid/content/Context;)Lcom/android/server/input/TbPenHaptic;
    .locals 2

    .line 111
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    if-nez v0, :cond_1

    if-eqz p0, :cond_1

    .line 113
    sget-object v1, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    monitor-enter v1

    .line 114
    :try_start_0
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    if-nez v0, :cond_0

    .line 115
    new-instance v0, Lcom/android/server/input/TbPenHaptic;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic;-><init>(Landroid/content/Context;)V

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    .line 117
    :cond_0
    sget-object p0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    .line 118
    monitor-exit v1

    return-object p0

    :catchall_0
    move-exception p0

    monitor-exit v1
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    throw p0

    :cond_1
    return-object v0
.end method

.method private init()V
    .locals 5

    .line 152
    new-instance v0, Landroid/content/IntentFilter;

    invoke-direct {v0}, Landroid/content/IntentFilter;-><init>()V

    .line 153
    const-string v1, "android.bluetooth.device.action.ACL_CONNECTED"

    invoke-virtual {v0, v1}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 154
    const-string v1, "android.bluetooth.device.action.ACL_DISCONNECTED"

    invoke-virtual {v0, v1}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 155
    const-string v1, "android.bluetooth.adapter.action.STATE_CHANGED"

    invoke-virtual {v0, v1}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 156
    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    new-instance v2, Lcom/android/server/input/TbPenHaptic$1;

    invoke-direct {v2, p0}, Lcom/android/server/input/TbPenHaptic$1;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    iget-object v3, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    const/4 v4, 0x0

    invoke-virtual {v1, v2, v0, v4, v3}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;)Landroid/content/Intent;

    .line 176
    new-instance v0, Lcom/android/server/input/TbPenHaptic$2;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic$2;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string v1, "UEVENT_TO=PEN_FRAMEWORK"

    .line 188
    invoke-virtual {v0, v1}, Lcom/android/server/input/TbPenHaptic$2;->startObserving(Ljava/lang/String;)V

    .line 191
    :try_start_0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    const-class v1, Landroid/bluetooth/BluetoothManager;

    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/bluetooth/BluetoothManager;

    invoke-virtual {v0}, Landroid/bluetooth/BluetoothManager;->getAdapter()Landroid/bluetooth/BluetoothAdapter;

    move-result-object v0

    if-eqz v0, :cond_1

    .line 192
    invoke-virtual {v0}, Landroid/bluetooth/BluetoothAdapter;->isEnabled()Z

    move-result v1

    if-eqz v1, :cond_1

    .line 193
    invoke-virtual {v0}, Landroid/bluetooth/BluetoothAdapter;->getBondedDevices()Ljava/util/Set;

    move-result-object v0

    invoke-interface {v0}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_0
    :goto_0
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v1

    if-eqz v1, :cond_1

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Landroid/bluetooth/BluetoothDevice;

    .line 195
    const-class v2, Landroid/bluetooth/BluetoothDevice;

    const-string v3, "isConnected"

    invoke-virtual {v2, v3, v4}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v2

    invoke-virtual {v2, v1, v4}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object v2

    check-cast v2, Ljava/lang/Boolean;

    invoke-virtual {v2}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v2

    if-eqz v2, :cond_0

    .line 196
    invoke-direct {p0, v1}, Lcom/android/server/input/TbPenHaptic;->connect(Landroid/bluetooth/BluetoothDevice;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    goto :goto_0

    :catchall_0
    move-exception p0

    .line 201
    const-string v0, "TbPenHaptic"

    const-string v1, "bonded devices"

    invoke-static {v0, v1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_1
    return-void
.end method

.method private static isProPen(Ljava/lang/String;)Z
    .locals 1

    if-eqz p0, :cond_0

    .line 206
    const-string v0, "Lenovo Tab Pen Pro"

    invoke-virtual {p0, v0}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z

    move-result p0

    if-eqz p0, :cond_0

    const/4 p0, 0x1

    return p0

    :cond_0
    const/4 p0, 0x0

    return p0
.end method

.method static synthetic lambda$safe$0(Ljava/lang/Runnable;Ljava/lang/String;)V
    .locals 1

    .line 99
    :try_start_0
    invoke-interface {p0}, Ljava/lang/Runnable;->run()V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return-void

    :catchall_0
    move-exception p0

    .line 101
    const-string v0, "TbPenHaptic"

    invoke-static {v0, p1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void
.end method

.method public static onKey(Landroid/content/Context;Landroid/view/KeyEvent;)V
    .locals 2

    .line 125
    invoke-virtual {p1}, Landroid/view/KeyEvent;->getScanCode()I

    move-result v0

    const/16 v1, 0xf9

    if-ne v0, v1, :cond_0

    invoke-virtual {p1}, Landroid/view/KeyEvent;->getKeyCode()I

    move-result v0

    if-nez v0, :cond_0

    invoke-virtual {p1}, Landroid/view/KeyEvent;->getAction()I

    move-result p1

    if-nez p1, :cond_0

    .line 126
    invoke-static {p0}, Lcom/android/server/input/TbPenHaptic;->onPen(Landroid/content/Context;)V

    :cond_0
    return-void
.end method

.method public static onPen(Landroid/content/Context;)V
    .locals 6

    .line 133
    :try_start_0
    invoke-static {p0}, Lcom/android/server/input/TbPenHaptic;->get(Landroid/content/Context;)Lcom/android/server/input/TbPenHaptic;

    move-result-object p0

    if-nez p0, :cond_0

    goto :goto_0

    .line 137
    :cond_0
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v0

    .line 138
    iget-boolean v2, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    if-eqz v2, :cond_1

    iget-wide v2, p0, Lcom/android/server/input/TbPenHaptic;->mLastPost:J

    sub-long v2, v0, v2

    const-wide/16 v4, 0x64

    cmp-long v2, v2, v4

    if-gez v2, :cond_1

    goto :goto_0

    .line 141
    :cond_1
    iput-wide v0, p0, Lcom/android/server/input/TbPenHaptic;->mLastPost:J

    const/4 v0, 0x1

    .line 142
    iput-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    .line 143
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 144
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mArm:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    .line 145
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    const-wide/16 v1, 0x2710

    invoke-virtual {v0, p0, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return-void

    :catchall_0
    move-exception p0

    .line 147
    const-string v0, "TbPenHaptic"

    const-string v1, "onPen"

    invoke-static {v0, v1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :goto_0
    return-void
.end method

.method private post(Ljava/lang/String;Ljava/lang/Runnable;)V
    .locals 0

    .line 107
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    invoke-static {p1, p2}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p1

    invoke-virtual {p0, p1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method private pump()V
    .locals 9

    .line 357
    :goto_0
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mWriting:Z

    if-nez v0, :cond_4

    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_4

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-eqz v0, :cond_4

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v0}, Ljava/util/ArrayDeque;->isEmpty()Z

    move-result v0

    if-nez v0, :cond_4

    .line 358
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v0}, Ljava/util/ArrayDeque;->poll()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, [Ljava/lang/Object;

    .line 359
    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    const/4 v2, 0x0

    aget-object v3, v0, v2

    check-cast v3, Ljava/util/UUID;

    invoke-virtual {v1, v3}, Landroid/bluetooth/BluetoothGatt;->getService(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattService;

    move-result-object v1

    const/4 v3, 0x1

    if-nez v1, :cond_0

    const/4 v1, 0x0

    goto :goto_1

    .line 360
    :cond_0
    aget-object v4, v0, v3

    check-cast v4, Ljava/util/UUID;

    invoke-virtual {v1, v4}, Landroid/bluetooth/BluetoothGattService;->getCharacteristic(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattCharacteristic;

    move-result-object v1

    .line 361
    :goto_1
    const-string v4, "TbPenHaptic"

    if-nez v1, :cond_1

    .line 362
    aget-object v0, v0, v3

    invoke-static {v0}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v0

    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "no characteristic "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-static {v4, v0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    goto :goto_0

    .line 365
    :cond_1
    iget-object v5, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    const/4 v6, 0x2

    aget-object v7, v0, v6

    check-cast v7, [B

    invoke-virtual {v1}, Landroid/bluetooth/BluetoothGattCharacteristic;->getWriteType()I

    move-result v8

    invoke-virtual {v5, v1, v7, v8}, Landroid/bluetooth/BluetoothGatt;->writeCharacteristic(Landroid/bluetooth/BluetoothGattCharacteristic;[BI)I

    move-result v1

    .line 366
    aget-object v5, v0, v3

    invoke-static {v5}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v5

    aget-object v6, v0, v6

    check-cast v6, [B

    invoke-static {v6}, Ljava/util/Arrays;->toString([B)Ljava/lang/String;

    move-result-object v6

    new-instance v7, Ljava/lang/StringBuilder;

    const-string v8, "write "

    invoke-direct {v7, v8}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v7, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v5, " "

    invoke-virtual {v7, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v7, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v5, " -> "

    invoke-virtual {v7, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v7, v1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v7}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v5

    invoke-static {v4, v5}, Landroid/util/Slog;->d(Ljava/lang/String;Ljava/lang/String;)I

    if-nez v1, :cond_2

    .line 368
    iput-boolean v3, p0, Lcom/android/server/input/TbPenHaptic;->mWriting:Z

    .line 369
    iput v2, p0, Lcom/android/server/input/TbPenHaptic;->mTries:I

    goto/16 :goto_0

    .line 370
    :cond_2
    iget v1, p0, Lcom/android/server/input/TbPenHaptic;->mTries:I

    add-int/2addr v1, v3

    iput v1, p0, Lcom/android/server/input/TbPenHaptic;->mTries:I

    const/4 v5, 0x5

    if-ge v1, v5, :cond_3

    .line 372
    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v1, v0}, Ljava/util/ArrayDeque;->addFirst(Ljava/lang/Object;)V

    .line 373
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    new-instance v1, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;

    invoke-direct {v1, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string p0, "retry"

    invoke-static {p0, v1}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    const-wide/16 v1, 0xc8

    invoke-virtual {v0, p0, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void

    .line 376
    :cond_3
    aget-object v0, v0, v3

    invoke-static {v0}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v0

    new-instance v1, Ljava/lang/StringBuilder;

    const-string v3, "giving up on "

    invoke-direct {v1, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-static {v4, v0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    .line 377
    iput v2, p0, Lcom/android/server/input/TbPenHaptic;->mTries:I

    goto/16 :goto_0

    :cond_4
    return-void
.end method

.method private ready(Landroid/bluetooth/BluetoothGatt;I)V
    .locals 4

    .line 277
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    invoke-virtual {p1, v0}, Landroid/bluetooth/BluetoothGatt;->getService(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattService;

    move-result-object p1

    .line 278
    const-string v1, "TbPenHaptic"

    if-nez p2, :cond_2

    if-eqz p1, :cond_2

    sget-object v2, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    invoke-virtual {p1, v2}, Landroid/bluetooth/BluetoothGattService;->getCharacteristic(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattCharacteristic;

    move-result-object p1

    if-nez p1, :cond_0

    goto :goto_0

    :cond_0
    const/4 p1, 0x1

    .line 282
    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    .line 283
    invoke-static {p1}, Lcom/android/server/input/TbPenHaptic;->setTouchHaptics(I)Z

    move-result p2

    .line 284
    new-instance v2, Ljava/lang/StringBuilder;

    const-string v3, "ready, touch haptics "

    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v2, p2}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p2

    invoke-static {v1, p2}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 286
    sget-object p2, Lcom/android/server/input/TbPenHaptic;->CHAR_SWITCH:Ljava/util/UUID;

    new-array v1, p1, [B

    const/4 v2, 0x0

    aput-byte p1, v1, v2

    invoke-direct {p0, v0, p2, v1}, Lcom/android/server/input/TbPenHaptic;->write(Ljava/util/UUID;Ljava/util/UUID;[B)V

    .line 287
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->sendTouchMode()V

    .line 288
    iget-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    if-eqz p1, :cond_1

    .line 289
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->arm()V

    :cond_1
    return-void

    .line 279
    :cond_2
    :goto_0
    new-instance p0, Ljava/lang/StringBuilder;

    const-string p1, "no haptic service (status "

    invoke-direct {p0, p1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {p0, p2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string p1, ")"

    invoke-virtual {p0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {p0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method

.method private release(Ljava/lang/String;)V
    .locals 2

    .line 294
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-nez v0, :cond_0

    return-void

    .line 297
    :cond_0
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "release: "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    const-string v0, "TbPenHaptic"

    invoke-static {v0, p1}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 298
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-eqz p1, :cond_1

    .line 299
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->disconnect()V

    .line 300
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->close()V

    :cond_1
    const/4 p1, 0x0

    .line 302
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    .line 303
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mDevice:Landroid/bluetooth/BluetoothDevice;

    .line 304
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mAddress:Ljava/lang/String;

    const/4 p1, 0x0

    .line 305
    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    .line 306
    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mArmed:Z

    .line 307
    iput-boolean p1, p0, Lcom/android/server/input/TbPenHaptic;->mWriting:Z

    .line 308
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {p0}, Ljava/util/ArrayDeque;->clear()V

    .line 309
    invoke-static {p1}, Lcom/android/server/input/TbPenHaptic;->setTouchHaptics(I)Z

    return-void
.end method

.method private static safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;
    .locals 1

    .line 97
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;

    invoke-direct {v0, p1, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;-><init>(Ljava/lang/Runnable;Ljava/lang/String;)V

    return-object v0
.end method

.method private sendTouchMode()V
    .locals 5

    .line 345
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_0

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mTouchMode:Ljava/lang/String;

    if-eqz v0, :cond_0

    .line 346
    sget-object v1, Lcom/android/server/input/TbPenHaptic;->SENSOR_SERVICE:Ljava/util/UUID;

    sget-object v2, Lcom/android/server/input/TbPenHaptic;->CHAR_SENSOR:Ljava/util/UUID;

    new-instance v3, Ljava/lang/StringBuilder;

    const-string v4, "0700"

    invoke-direct {v3, v4}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v3, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v0}, Ljava/lang/String;->getBytes()[B

    move-result-object v0

    invoke-direct {p0, v1, v2, v0}, Lcom/android/server/input/TbPenHaptic;->write(Ljava/util/UUID;Ljava/util/UUID;[B)V

    :cond_0
    return-void
.end method

.method private static setTouchHaptics(I)Z
    .locals 7

    const-string v0, "setHaptics "

    .line 384
    const-string v1, "vendor.lenovo.hardware.touchscreen.ITouchscreen/default"

    invoke-static {v1}, Landroid/os/ServiceManager;->checkService(Ljava/lang/String;)Landroid/os/IBinder;

    move-result-object v1

    .line 385
    const-string v2, "TbPenHaptic"

    const/4 v3, 0x0

    if-nez v1, :cond_0

    .line 386
    const-string p0, "no vendor.lenovo.hardware.touchscreen.ITouchscreen"

    invoke-static {v2, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    return v3

    .line 389
    :cond_0
    invoke-static {}, Landroid/os/Parcel;->obtain()Landroid/os/Parcel;

    move-result-object v4

    .line 390
    invoke-static {}, Landroid/os/Parcel;->obtain()Landroid/os/Parcel;

    move-result-object v5

    .line 392
    :try_start_0
    const-string v6, "vendor.lenovo.hardware.touchscreen.ITouchscreen"

    invoke-virtual {v4, v6}, Landroid/os/Parcel;->writeInterfaceToken(Ljava/lang/String;)V

    .line 393
    invoke-virtual {v4, p0}, Landroid/os/Parcel;->writeInt(I)V

    const/16 v6, 0xe

    .line 394
    invoke-interface {v1, v6, v4, v5, v3}, Landroid/os/IBinder;->transact(ILandroid/os/Parcel;Landroid/os/Parcel;I)Z

    .line 395
    invoke-virtual {v5}, Landroid/os/Parcel;->readException()V

    .line 396
    invoke-virtual {v5}, Landroid/os/Parcel;->readBoolean()Z

    move-result p0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 401
    invoke-virtual {v4}, Landroid/os/Parcel;->recycle()V

    .line 402
    invoke-virtual {v5}, Landroid/os/Parcel;->recycle()V

    return p0

    :catchall_0
    move-exception v1

    .line 398
    :try_start_1
    new-instance v6, Ljava/lang/StringBuilder;

    invoke-direct {v6, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v6, p0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v2, p0, v1}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_1

    .line 401
    invoke-virtual {v4}, Landroid/os/Parcel;->recycle()V

    .line 402
    invoke-virtual {v5}, Landroid/os/Parcel;->recycle()V

    return v3

    :catchall_1
    move-exception p0

    .line 401
    invoke-virtual {v4}, Landroid/os/Parcel;->recycle()V

    .line 402
    invoke-virtual {v5}, Landroid/os/Parcel;->recycle()V

    .line 403
    throw p0
.end method

.method private stop()V
    .locals 3

    const/4 v0, 0x0

    .line 337
    iput-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    .line 338
    iget-boolean v1, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v1, :cond_0

    iget-boolean v1, p0, Lcom/android/server/input/TbPenHaptic;->mArmed:Z

    if-eqz v1, :cond_0

    .line 339
    iput-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mArmed:Z

    .line 340
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    sget-object v1, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    const/4 v2, 0x4

    new-array v2, v2, [B

    fill-array-data v2, :array_0

    invoke-direct {p0, v0, v1, v2}, Lcom/android/server/input/TbPenHaptic;->write(Ljava/util/UUID;Ljava/util/UUID;[B)V

    :cond_0
    return-void

    nop

    :array_0
    .array-data 1
        0x0t
        0x0t
        0x0t
        0x0t
    .end array-data
.end method

.method private write(Ljava/util/UUID;Ljava/util/UUID;[B)V
    .locals 1

    .line 351
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    filled-new-array {p1, p2, p3}, [Ljava/lang/Object;

    move-result-object p1

    invoke-virtual {v0, p1}, Ljava/util/ArrayDeque;->add(Ljava/lang/Object;)Z

    .line 352
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->pump()V

    return-void
.end method
