.class public final Lcom/android/server/input/TbPenHaptic;
.super Ljava/lang/Object;
.source "TbPenHaptic.java"


# static fields
.field static final CHAR_CONTINUOUS:Ljava/util/UUID;

.field static final CHAR_SENSOR:Ljava/util/UUID;

.field static final CHAR_SWITCH:Ljava/util/UUID;

.field static final DISCOVER_TRIES:I = 0x3

.field static final HAPTIC_SERVICE:Ljava/util/UUID;

.field static final IDLE_MS:J = 0x2710L

.field static final SENSOR_SERVICE:Ljava/util/UUID;

.field static final STOP:[B

.field private static final TAG:Ljava/lang/String; = "TbPenHaptic"

.field static final TOUCH_HAL:Ljava/lang/String; = "vendor.lenovo.hardware.touchscreen.ITouchscreen"

.field static final TOUCH_SET_HAPTICS:I = 0xe

.field static final WRITE_TRIES:I = 0x5

.field private static volatile sInstance:Lcom/android/server/input/TbPenHaptic;

.field private static final sLock:Ljava/lang/Object;


# instance fields
.field private mAddress:Ljava/lang/String;

.field private final mArm:Ljava/lang/Runnable;

.field private final mContext:Landroid/content/Context;

.field private mDevice:Landroid/bluetooth/BluetoothDevice;

.field private mDiscoverTries:I

.field private mGatt:Landroid/bluetooth/BluetoothGatt;

.field private final mHandler:Landroid/os/Handler;

.field private mInFlight:[Ljava/lang/Object;

.field private mInUse:Z

.field private mLastEvent:J

.field private mLastPost:J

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

.field private mReconnect:Ljava/lang/Runnable;

.field private mReconnectAddress:Ljava/lang/String;

.field private mSentCon:[B

.field private final mStop:Ljava/lang/Runnable;

.field private mTouchMode:Ljava/lang/String;

.field private final mUnsupported:Ljava/util/HashSet;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/HashSet<",
            "Ljava/lang/String;",
            ">;"
        }
    .end annotation
.end field

.field private mWantCon:[B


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

.method public static synthetic $r8$lambda$WSWw1px7FCYkp1fpwFswPhnBGek(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothGatt;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->lambda$ready$0(Landroid/bluetooth/BluetoothGatt;)V

    return-void
.end method

.method public static synthetic $r8$lambda$g3c6rF6CuE9xpl3074yx6JOE8Gg(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->lambda$scheduleReconnect$0(Landroid/bluetooth/BluetoothDevice;)V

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

.method static bridge synthetic -$$Nest$fgetmReconnectAddress(Lcom/android/server/input/TbPenHaptic;)Ljava/lang/String;
    .locals 0

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mReconnectAddress:Ljava/lang/String;

    return-object p0
.end method

.method static bridge synthetic -$$Nest$fputmTouchMode(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V
    .locals 0

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mTouchMode:Ljava/lang/String;

    return-void
.end method

.method static bridge synthetic -$$Nest$mcancelReconnect(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->cancelReconnect()V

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

.method static bridge synthetic -$$Nest$mscheduleReconnect(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->scheduleReconnect(Landroid/bluetooth/BluetoothDevice;)V

    return-void
.end method

.method static bridge synthetic -$$Nest$msendTouchMode(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->sendTouchMode()V

    return-void
.end method

.method static bridge synthetic -$$Nest$munready(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->unready()V

    return-void
.end method

.method static bridge synthetic -$$Nest$mwritten(Lcom/android/server/input/TbPenHaptic;ZLjava/lang/String;)V
    .locals 0

    invoke-direct {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic;->written(ZLjava/lang/String;)V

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

    .line 61
    const-string v0, "00000000-000f-11e1-9ab4-0002a5d5c51b"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    .line 62
    const-string v0, "00000006-000f-11e1-9ab4-0002a5d5c51b"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    .line 63
    const-string v0, "0000000e-000f-11e1-9ab4-0002a5d5c51b"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->CHAR_SWITCH:Ljava/util/UUID;

    .line 64
    const-string v0, "0000fe40-cc7a-482a-984a-7f2ed5b3e512"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->SENSOR_SERVICE:Ljava/util/UUID;

    .line 65
    const-string v0, "0000fe41-cc7a-482a-984a-7f2ed5b3e512"

    invoke-static {v0}, Ljava/util/UUID;->fromString(Ljava/lang/String;)Ljava/util/UUID;

    move-result-object v0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->CHAR_SENSOR:Ljava/util/UUID;

    const/4 v0, 0x4

    .line 71
    new-array v0, v0, [B

    fill-array-data v0, :array_0

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->STOP:[B

    .line 74
    new-instance v0, Ljava/lang/Object;

    invoke-direct {v0}, Ljava/lang/Object;-><init>()V

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    return-void

    :array_0
    .array-data 1
        0x0t
        0x0t
        0x0t
        0x0t
    .end array-data
.end method

.method private constructor <init>(Landroid/content/Context;)V
    .locals 2

    .line 101
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    .line 78
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda4;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda4;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string v1, "arm"

    invoke-static {v1, v0}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object v0

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mArm:Ljava/lang/Runnable;

    .line 79
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda5;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda5;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string v1, "stop"

    invoke-static {v1, v0}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object v0

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    .line 81
    new-instance v0, Ljava/util/ArrayDeque;

    invoke-direct {v0}, Ljava/util/ArrayDeque;-><init>()V

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    .line 82
    new-instance v0, Ljava/util/HashSet;

    invoke-direct {v0}, Ljava/util/HashSet;-><init>()V

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mUnsupported:Ljava/util/HashSet;

    .line 102
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    .line 103
    new-instance p1, Landroid/os/HandlerThread;

    const-string v0, "TbPenHaptic"

    invoke-direct {p1, v0}, Landroid/os/HandlerThread;-><init>(Ljava/lang/String;)V

    .line 104
    invoke-virtual {p1}, Landroid/os/HandlerThread;->start()V

    .line 105
    new-instance v0, Landroid/os/Handler;

    invoke-virtual {p1}, Landroid/os/HandlerThread;->getLooper()Landroid/os/Looper;

    move-result-object p1

    invoke-direct {v0, p1}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    .line 106
    new-instance p1, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda6;

    invoke-direct {p1, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda6;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string p0, "init"

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    invoke-virtual {v0, p0}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method private arm()V
    .locals 6

    .line 395
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_5

    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->inUse()Z

    move-result v0

    if-nez v0, :cond_0

    goto :goto_2

    .line 398
    :cond_0
    const-string v0, "pen_haptic_feedback"

    const/4 v1, 0x1

    invoke-direct {p0, v0, v1}, Lcom/android/server/input/TbPenHaptic;->global(Ljava/lang/String;I)I

    move-result v0

    if-eq v0, v1, :cond_1

    .line 399
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->STOP:[B

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    goto :goto_1

    .line 401
    :cond_1
    const-string v0, "pen_haptic_level"

    const/4 v2, 0x5

    invoke-direct {p0, v0, v2}, Lcom/android/server/input/TbPenHaptic;->global(Ljava/lang/String;I)I

    move-result v0

    invoke-static {v2, v0}, Ljava/lang/Math;->min(II)I

    move-result v0

    const/4 v2, 0x0

    invoke-static {v2, v0}, Ljava/lang/Math;->max(II)I

    move-result v0

    .line 402
    const-string v3, "pen_haptic_brush"

    const/16 v4, 0x20

    invoke-direct {p0, v3, v4}, Lcom/android/server/input/TbPenHaptic;->global(Ljava/lang/String;I)I

    move-result v3

    if-lt v3, v4, :cond_3

    const/16 v5, 0x24

    if-le v3, v5, :cond_2

    goto :goto_0

    :cond_2
    move v4, v3

    .line 406
    :cond_3
    :goto_0
    const-string v3, "pen_haptic_sound"

    invoke-direct {p0, v3, v1}, Lcom/android/server/input/TbPenHaptic;->global(Ljava/lang/String;I)I

    move-result v3

    if-eq v3, v1, :cond_4

    add-int/lit8 v4, v4, 0x5

    :cond_4
    int-to-byte v3, v4

    int-to-byte v0, v0

    .line 409
    iget-boolean v4, p0, Lcom/android/server/input/TbPenHaptic;->mPro2:Z

    int-to-byte v4, v4

    const/4 v5, 0x4

    new-array v5, v5, [B

    aput-byte v3, v5, v2

    aput-byte v0, v5, v1

    const/4 v0, 0x2

    aput-byte v1, v5, v0

    const/4 v0, 0x3

    aput-byte v4, v5, v0

    iput-object v5, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    .line 411
    :goto_1
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->syncCon()V

    :cond_5
    :goto_2
    return-void
.end method

.method private cancelReconnect()V
    .locals 3

    .line 324
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mReconnect:Ljava/lang/Runnable;

    const/4 v1, 0x0

    if-eqz v0, :cond_0

    .line 325
    iget-object v2, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    invoke-virtual {v2, v0}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 326
    iput-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mReconnect:Ljava/lang/Runnable;

    .line 328
    :cond_0
    iput-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mReconnectAddress:Ljava/lang/String;

    return-void
.end method

.method private connect(Landroid/bluetooth/BluetoothDevice;)V
    .locals 9

    if-eqz p1, :cond_2

    .line 246
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-nez v0, :cond_2

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mUnsupported:Ljava/util/HashSet;

    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getAddress()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {v0, v1}, Ljava/util/HashSet;->contains(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_0

    goto :goto_0

    .line 251
    :cond_0
    :try_start_0
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getName()Ljava/lang/String;

    move-result-object v0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 255
    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->isProPen(Ljava/lang/String;)Z

    move-result v1

    if-nez v1, :cond_1

    goto :goto_0

    .line 258
    :cond_1
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->cancelReconnect()V

    .line 259
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mDevice:Landroid/bluetooth/BluetoothDevice;

    .line 260
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getAddress()Ljava/lang/String;

    move-result-object v1

    iput-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mAddress:Ljava/lang/String;

    .line 261
    const-string v1, "Lenovo Tab Pen Pro 2"

    invoke-virtual {v0, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    iput-boolean v1, p0, Lcom/android/server/input/TbPenHaptic;->mPro2:Z

    const/4 v1, 0x0

    .line 262
    iput v1, p0, Lcom/android/server/input/TbPenHaptic;->mDiscoverTries:I

    .line 263
    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "connect "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    const-string v1, "TbPenHaptic"

    invoke-static {v1, v0}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 264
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

.method private static get(Landroid/content/Context;)Lcom/android/server/input/TbPenHaptic;
    .locals 2

    .line 125
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    if-nez v0, :cond_1

    if-eqz p0, :cond_1

    .line 127
    sget-object v1, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    monitor-enter v1

    .line 128
    :try_start_0
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    if-nez v0, :cond_0

    .line 129
    new-instance v0, Lcom/android/server/input/TbPenHaptic;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic;-><init>(Landroid/content/Context;)V

    sput-object v0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    .line 131
    :cond_0
    sget-object p0, Lcom/android/server/input/TbPenHaptic;->sInstance:Lcom/android/server/input/TbPenHaptic;

    .line 132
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

.method private global(Ljava/lang/String;I)I
    .locals 0

    .line 390
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    invoke-virtual {p0}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object p0

    invoke-static {p0, p1, p2}, Landroid/provider/Settings$Global;->getInt(Landroid/content/ContentResolver;Ljava/lang/String;I)I

    move-result p0

    return p0
.end method

.method private inUse()Z
    .locals 1

    .line 169
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    monitor-enter v0

    .line 170
    :try_start_0
    iget-boolean p0, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    monitor-exit v0

    return p0

    :catchall_0
    move-exception p0

    .line 171
    monitor-exit v0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    throw p0
.end method

.method private init()V
    .locals 5

    .line 175
    new-instance v0, Landroid/content/IntentFilter;

    invoke-direct {v0}, Landroid/content/IntentFilter;-><init>()V

    .line 176
    const-string v1, "android.bluetooth.device.action.ACL_CONNECTED"

    invoke-virtual {v0, v1}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 177
    const-string v1, "android.bluetooth.device.action.ACL_DISCONNECTED"

    invoke-virtual {v0, v1}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 178
    const-string v1, "android.bluetooth.adapter.action.STATE_CHANGED"

    invoke-virtual {v0, v1}, Landroid/content/IntentFilter;->addAction(Ljava/lang/String;)V

    .line 179
    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    new-instance v2, Lcom/android/server/input/TbPenHaptic$1;

    invoke-direct {v2, p0}, Lcom/android/server/input/TbPenHaptic$1;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const/4 v3, 0x0

    iget-object v4, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    invoke-virtual {v1, v2, v0, v3, v4}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;)Landroid/content/Intent;

    .line 204
    new-instance v0, Lcom/android/server/input/TbPenHaptic$2;

    invoke-direct {v0, p0}, Lcom/android/server/input/TbPenHaptic$2;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string v1, "UEVENT_TO=PEN_FRAMEWORK"

    .line 216
    invoke-virtual {v0, v1}, Lcom/android/server/input/TbPenHaptic$2;->startObserving(Ljava/lang/String;)V

    .line 219
    :try_start_0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mContext:Landroid/content/Context;

    const-class v1, Landroid/bluetooth/BluetoothManager;

    invoke-virtual {v0, v1}, Landroid/content/Context;->getSystemService(Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/bluetooth/BluetoothManager;

    invoke-virtual {v0}, Landroid/bluetooth/BluetoothManager;->getAdapter()Landroid/bluetooth/BluetoothAdapter;

    move-result-object v0

    if-eqz v0, :cond_1

    .line 220
    invoke-virtual {v0}, Landroid/bluetooth/BluetoothAdapter;->isEnabled()Z

    move-result v1

    if-eqz v1, :cond_1

    .line 221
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

    .line 222
    invoke-static {v1}, Lcom/android/server/input/TbPenHaptic;->isConnected(Landroid/bluetooth/BluetoothDevice;)Z

    move-result v2

    if-eqz v2, :cond_0

    .line 223
    invoke-direct {p0, v1}, Lcom/android/server/input/TbPenHaptic;->connect(Landroid/bluetooth/BluetoothDevice;)V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    goto :goto_0

    :catchall_0
    move-exception p0

    .line 228
    const-string v0, "TbPenHaptic"

    const-string v1, "bonded devices"

    invoke-static {v0, v1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_1
    return-void
.end method

.method private static isConnected(Landroid/bluetooth/BluetoothDevice;)Z
    .locals 3

    .line 235
    :try_start_0
    const-class v0, Landroid/bluetooth/BluetoothDevice;

    const-string v1, "isConnected"

    const/4 v2, 0x0

    invoke-virtual {v0, v1, v2}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object v0

    invoke-virtual {v0, p0, v2}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0

    check-cast p0, Ljava/lang/Boolean;

    invoke-virtual {p0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result p0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return p0

    :catchall_0
    const/4 p0, 0x0

    return p0
.end method

.method private static isProPen(Ljava/lang/String;)Z
    .locals 1

    if-eqz p0, :cond_0

    .line 242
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

.method private synthetic lambda$ready$0(Landroid/bluetooth/BluetoothGatt;)V
    .locals 1

    .line 336
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-ne p1, v0, :cond_0

    iget-boolean p0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-nez p0, :cond_0

    .line 337
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->discoverServices()Z

    :cond_0
    return-void
.end method

.method static synthetic lambda$safe$0(Ljava/lang/Runnable;Ljava/lang/String;)V
    .locals 1

    .line 113
    :try_start_0
    invoke-interface {p0}, Ljava/lang/Runnable;->run()V
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return-void

    :catchall_0
    move-exception p0

    .line 115
    const-string v0, "TbPenHaptic"

    invoke-static {v0, p1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void
.end method

.method private synthetic lambda$scheduleReconnect$0(Landroid/bluetooth/BluetoothDevice;)V
    .locals 1

    const/4 v0, 0x0

    .line 314
    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mReconnect:Ljava/lang/Runnable;

    .line 315
    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mReconnectAddress:Ljava/lang/String;

    .line 316
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-nez v0, :cond_0

    invoke-static {p1}, Lcom/android/server/input/TbPenHaptic;->isConnected(Landroid/bluetooth/BluetoothDevice;)Z

    move-result v0

    if-eqz v0, :cond_0

    .line 317
    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->connect(Landroid/bluetooth/BluetoothDevice;)V

    :cond_0
    return-void
.end method

.method public static onKey(Landroid/content/Context;Landroid/view/KeyEvent;)V
    .locals 2

    .line 139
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

    .line 140
    invoke-static {p0}, Lcom/android/server/input/TbPenHaptic;->onPen(Landroid/content/Context;)V

    :cond_0
    return-void
.end method

.method public static onPen(Landroid/content/Context;)V
    .locals 7

    .line 147
    :try_start_0
    invoke-static {p0}, Lcom/android/server/input/TbPenHaptic;->get(Landroid/content/Context;)Lcom/android/server/input/TbPenHaptic;

    move-result-object p0

    if-nez p0, :cond_0

    goto :goto_0

    .line 151
    :cond_0
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v0

    .line 152
    sget-object v2, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    monitor-enter v2
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_1

    .line 153
    :try_start_1
    iput-wide v0, p0, Lcom/android/server/input/TbPenHaptic;->mLastEvent:J

    .line 154
    iget-boolean v3, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    if-eqz v3, :cond_1

    iget-wide v3, p0, Lcom/android/server/input/TbPenHaptic;->mLastPost:J

    sub-long v3, v0, v3

    const-wide/16 v5, 0x64

    cmp-long v3, v3, v5

    if-gez v3, :cond_1

    .line 155
    monitor-exit v2

    return-void

    .line 157
    :cond_1
    iput-wide v0, p0, Lcom/android/server/input/TbPenHaptic;->mLastPost:J

    const/4 v0, 0x1

    .line 158
    iput-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    .line 159
    monitor-exit v2
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_0

    .line 160
    :try_start_2
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 161
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mArm:Ljava/lang/Runnable;

    invoke-virtual {v0, v1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    .line 162
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    const-wide/16 v1, 0x2710

    invoke-virtual {v0, p0, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z
    :try_end_2
    .catchall {:try_start_2 .. :try_end_2} :catchall_1

    return-void

    :catchall_0
    move-exception p0

    .line 159
    :try_start_3
    monitor-exit v2
    :try_end_3
    .catchall {:try_start_3 .. :try_end_3} :catchall_0

    :try_start_4
    throw p0
    :try_end_4
    .catchall {:try_start_4 .. :try_end_4} :catchall_1

    :catchall_1
    move-exception p0

    .line 164
    const-string v0, "TbPenHaptic"

    const-string v1, "onPen"

    invoke-static {v0, v1, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :goto_0
    return-void
.end method

.method private post(Ljava/lang/String;Ljava/lang/Runnable;)V
    .locals 0

    .line 121
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    invoke-static {p1, p2}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p1

    invoke-virtual {p0, p1}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    return-void
.end method

.method private pump()V
    .locals 9

    .line 460
    :cond_0
    :goto_0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mInFlight:[Ljava/lang/Object;

    if-nez v0, :cond_3

    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_3

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-eqz v0, :cond_3

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v0}, Ljava/util/ArrayDeque;->isEmpty()Z

    move-result v0

    if-nez v0, :cond_3

    .line 461
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v0}, Ljava/util/ArrayDeque;->poll()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, [Ljava/lang/Object;

    .line 462
    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    const/4 v2, 0x0

    aget-object v3, v0, v2

    check-cast v3, Ljava/util/UUID;

    invoke-virtual {v1, v3}, Landroid/bluetooth/BluetoothGatt;->getService(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattService;

    move-result-object v1

    const/4 v3, 0x1

    if-nez v1, :cond_1

    const/4 v1, 0x0

    goto :goto_1

    .line 463
    :cond_1
    aget-object v4, v0, v3

    check-cast v4, Ljava/util/UUID;

    invoke-virtual {v1, v4}, Landroid/bluetooth/BluetoothGattService;->getCharacteristic(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattCharacteristic;

    move-result-object v1

    .line 464
    :goto_1
    const-string v4, "TbPenHaptic"

    if-nez v1, :cond_2

    .line 465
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

    .line 468
    :cond_2
    iget-object v5, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    const/4 v6, 0x2

    aget-object v7, v0, v6

    check-cast v7, [B

    invoke-virtual {v1}, Landroid/bluetooth/BluetoothGattCharacteristic;->getWriteType()I

    move-result v8

    invoke-virtual {v5, v1, v7, v8}, Landroid/bluetooth/BluetoothGatt;->writeCharacteristic(Landroid/bluetooth/BluetoothGattCharacteristic;[BI)I

    move-result v1

    .line 469
    aget-object v3, v0, v3

    invoke-static {v3}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object v3

    aget-object v5, v0, v6

    check-cast v5, [B

    invoke-static {v5}, Ljava/util/Arrays;->toString([B)Ljava/lang/String;

    move-result-object v5

    new-instance v6, Ljava/lang/StringBuilder;

    const-string v7, "write "

    invoke-direct {v6, v7}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v6, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v3, " "

    invoke-virtual {v6, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6, v5}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v3, " -> "

    invoke-virtual {v6, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v6, v1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    invoke-static {v4, v3}, Landroid/util/Slog;->d(Ljava/lang/String;Ljava/lang/String;)I

    .line 470
    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mInFlight:[Ljava/lang/Object;

    if-eqz v1, :cond_0

    .line 472
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v3, "start "

    invoke-direct {v0, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    invoke-direct {p0, v2, v0}, Lcom/android/server/input/TbPenHaptic;->written(ZLjava/lang/String;)V

    :cond_3
    return-void
.end method

.method private ready(Landroid/bluetooth/BluetoothGatt;I)V
    .locals 4

    .line 332
    const-string v0, "TbPenHaptic"

    const/4 v1, 0x1

    if-eqz p2, :cond_1

    .line 333
    iget v2, p0, Lcom/android/server/input/TbPenHaptic;->mDiscoverTries:I

    add-int/2addr v2, v1

    iput v2, p0, Lcom/android/server/input/TbPenHaptic;->mDiscoverTries:I

    const/4 v1, 0x3

    if-ge v2, v1, :cond_0

    .line 334
    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "service discovery status "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, p2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string p2, ", retrying"

    invoke-virtual {v1, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p2

    invoke-static {v0, p2}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    .line 335
    iget-object p2, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;

    invoke-direct {v0, p0, p1}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;-><init>(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothGatt;)V

    const-string p0, "discover"

    invoke-static {p0, v0}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    const-wide/16 v0, 0x3e8

    invoke-virtual {p2, p0, v0, v1}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void

    .line 341
    :cond_0
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mDevice:Landroid/bluetooth/BluetoothDevice;

    .line 342
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "service discovery failed ("

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string p2, ")"

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p2

    invoke-direct {p0, p2}, Lcom/android/server/input/TbPenHaptic;->release(Ljava/lang/String;)V

    .line 343
    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->scheduleReconnect(Landroid/bluetooth/BluetoothDevice;)V

    return-void

    .line 347
    :cond_1
    sget-object p2, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    invoke-virtual {p1, p2}, Landroid/bluetooth/BluetoothGatt;->getService(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattService;

    move-result-object p1

    if-eqz p1, :cond_4

    .line 348
    sget-object v2, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    invoke-virtual {p1, v2}, Landroid/bluetooth/BluetoothGattService;->getCharacteristic(Ljava/util/UUID;)Landroid/bluetooth/BluetoothGattCharacteristic;

    move-result-object p1

    if-nez p1, :cond_2

    goto :goto_0

    .line 354
    :cond_2
    iput-boolean v1, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    const/4 p1, 0x0

    .line 355
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mSentCon:[B

    .line 356
    invoke-static {v1}, Lcom/android/server/input/TbPenHaptic;->setTouchHaptics(I)Z

    move-result p1

    .line 357
    new-instance v2, Ljava/lang/StringBuilder;

    const-string v3, "ready, touch haptics "

    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v2, p1}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;

    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v0, p1}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 359
    sget-object p1, Lcom/android/server/input/TbPenHaptic;->CHAR_SWITCH:Ljava/util/UUID;

    new-array v0, v1, [B

    const/4 v2, 0x0

    aput-byte v1, v0, v2

    invoke-direct {p0, p2, p1, v0}, Lcom/android/server/input/TbPenHaptic;->write(Ljava/util/UUID;Ljava/util/UUID;[B)V

    .line 360
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->sendTouchMode()V

    .line 361
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->inUse()Z

    move-result p1

    if-eqz p1, :cond_3

    .line 362
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->arm()V

    :cond_3
    return-void

    .line 350
    :cond_4
    :goto_0
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mUnsupported:Ljava/util/HashSet;

    iget-object p2, p0, Lcom/android/server/input/TbPenHaptic;->mAddress:Ljava/lang/String;

    invoke-virtual {p1, p2}, Ljava/util/HashSet;->add(Ljava/lang/Object;)Z

    .line 351
    const-string p1, "no haptic service"

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic;->release(Ljava/lang/String;)V

    return-void
.end method

.method private release(Ljava/lang/String;)V
    .locals 2

    .line 375
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->cancelReconnect()V

    .line 376
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    if-nez v0, :cond_0

    return-void

    .line 379
    :cond_0
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "release: "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    const-string v0, "TbPenHaptic"

    invoke-static {v0, p1}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 380
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->disconnect()V

    .line 381
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->close()V

    const/4 p1, 0x0

    .line 382
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mGatt:Landroid/bluetooth/BluetoothGatt;

    .line 383
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mDevice:Landroid/bluetooth/BluetoothDevice;

    .line 384
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mAddress:Ljava/lang/String;

    .line 385
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->unready()V

    const/4 p0, 0x0

    .line 386
    invoke-static {p0}, Lcom/android/server/input/TbPenHaptic;->setTouchHaptics(I)Z

    return-void
.end method

.method private static safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;
    .locals 1

    .line 111
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda3;

    invoke-direct {v0, p1, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda3;-><init>(Ljava/lang/Runnable;Ljava/lang/String;)V

    return-object v0
.end method

.method private scheduleReconnect(Landroid/bluetooth/BluetoothDevice;)V
    .locals 2

    .line 308
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->cancelReconnect()V

    if-nez p1, :cond_0

    return-void

    .line 312
    :cond_0
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getAddress()Ljava/lang/String;

    move-result-object v0

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mReconnectAddress:Ljava/lang/String;

    .line 313
    new-instance v0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;

    invoke-direct {v0, p0, p1}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;-><init>(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V

    const-string p1, "reconnect"

    invoke-static {p1, v0}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p1

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mReconnect:Ljava/lang/Runnable;

    .line 320
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    const-wide/16 v0, 0x7d0

    invoke-virtual {p0, p1, v0, v1}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void
.end method

.method private sendTouchMode()V
    .locals 5

    .line 448
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_0

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mTouchMode:Ljava/lang/String;

    if-eqz v0, :cond_0

    .line 449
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

    .line 508
    const-string v1, "vendor.lenovo.hardware.touchscreen.ITouchscreen/default"

    invoke-static {v1}, Landroid/os/ServiceManager;->checkService(Ljava/lang/String;)Landroid/os/IBinder;

    move-result-object v1

    .line 509
    const-string v2, "TbPenHaptic"

    const/4 v3, 0x0

    if-nez v1, :cond_0

    .line 510
    const-string p0, "no vendor.lenovo.hardware.touchscreen.ITouchscreen"

    invoke-static {v2, p0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    return v3

    .line 513
    :cond_0
    invoke-static {}, Landroid/os/Parcel;->obtain()Landroid/os/Parcel;

    move-result-object v4

    .line 514
    invoke-static {}, Landroid/os/Parcel;->obtain()Landroid/os/Parcel;

    move-result-object v5

    .line 516
    :try_start_0
    const-string v6, "vendor.lenovo.hardware.touchscreen.ITouchscreen"

    invoke-virtual {v4, v6}, Landroid/os/Parcel;->writeInterfaceToken(Ljava/lang/String;)V

    .line 517
    invoke-virtual {v4, p0}, Landroid/os/Parcel;->writeInt(I)V

    const/16 v6, 0xe

    .line 518
    invoke-interface {v1, v6, v4, v5, v3}, Landroid/os/IBinder;->transact(ILandroid/os/Parcel;Landroid/os/Parcel;I)Z

    .line 519
    invoke-virtual {v5}, Landroid/os/Parcel;->readException()V

    .line 520
    invoke-virtual {v5}, Landroid/os/Parcel;->readBoolean()Z

    move-result p0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 525
    invoke-virtual {v4}, Landroid/os/Parcel;->recycle()V

    .line 526
    invoke-virtual {v5}, Landroid/os/Parcel;->recycle()V

    return p0

    :catchall_0
    move-exception v1

    .line 522
    :try_start_1
    new-instance v6, Ljava/lang/StringBuilder;

    invoke-direct {v6, v0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v6, p0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p0

    invoke-static {v2, p0, v1}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_1

    .line 525
    invoke-virtual {v4}, Landroid/os/Parcel;->recycle()V

    .line 526
    invoke-virtual {v5}, Landroid/os/Parcel;->recycle()V

    return v3

    :catchall_1
    move-exception p0

    .line 525
    invoke-virtual {v4}, Landroid/os/Parcel;->recycle()V

    .line 526
    invoke-virtual {v5}, Landroid/os/Parcel;->recycle()V

    .line 527
    throw p0
.end method

.method private stop()V
    .locals 6

    .line 416
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->sLock:Ljava/lang/Object;

    monitor-enter v0

    .line 417
    :try_start_0
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v1

    iget-wide v3, p0, Lcom/android/server/input/TbPenHaptic;->mLastEvent:J

    sub-long/2addr v1, v3

    const-wide/16 v3, 0x2710

    cmp-long v5, v1, v3

    if-gez v5, :cond_0

    .line 419
    iget-object v5, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mStop:Ljava/lang/Runnable;

    sub-long/2addr v3, v1

    invoke-virtual {v5, p0, v3, v4}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    .line 420
    monitor-exit v0

    return-void

    :cond_0
    const/4 v1, 0x0

    .line 422
    iput-boolean v1, p0, Lcom/android/server/input/TbPenHaptic;->mInUse:Z

    .line 423
    monitor-exit v0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    .line 424
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_1

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    if-eqz v0, :cond_1

    .line 425
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->STOP:[B

    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    .line 426
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->syncCon()V

    :cond_1
    return-void

    :catchall_0
    move-exception p0

    .line 423
    :try_start_1
    monitor-exit v0
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_0

    throw p0
.end method

.method private syncCon()V
    .locals 5

    .line 432
    iget-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    if-eqz v0, :cond_4

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    if-eqz v0, :cond_4

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mSentCon:[B

    invoke-static {v0, v1}, Ljava/util/Arrays;->equals([B[B)Z

    move-result v0

    if-eqz v0, :cond_0

    goto :goto_0

    .line 435
    :cond_0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mInFlight:[Ljava/lang/Object;

    const/4 v1, 0x1

    if-eqz v0, :cond_1

    sget-object v2, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    aget-object v0, v0, v1

    invoke-virtual {v2, v0}, Ljava/util/UUID;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_1

    goto :goto_0

    .line 438
    :cond_1
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v0}, Ljava/util/ArrayDeque;->iterator()Ljava/util/Iterator;

    move-result-object v0

    :cond_2
    invoke-interface {v0}, Ljava/util/Iterator;->hasNext()Z

    move-result v2

    if-eqz v2, :cond_3

    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v2

    check-cast v2, [Ljava/lang/Object;

    .line 439
    sget-object v3, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    aget-object v4, v2, v1

    invoke-virtual {v3, v4}, Ljava/util/UUID;->equals(Ljava/lang/Object;)Z

    move-result v3

    if-eqz v3, :cond_2

    const/4 v0, 0x2

    .line 440
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    aput-object p0, v2, v0

    return-void

    .line 444
    :cond_3
    sget-object v0, Lcom/android/server/input/TbPenHaptic;->HAPTIC_SERVICE:Ljava/util/UUID;

    sget-object v1, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    iget-object v2, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    invoke-direct {p0, v0, v1, v2}, Lcom/android/server/input/TbPenHaptic;->write(Ljava/util/UUID;Ljava/util/UUID;[B)V

    :cond_4
    :goto_0
    return-void
.end method

.method private unready()V
    .locals 2

    const/4 v0, 0x0

    .line 367
    iput-boolean v0, p0, Lcom/android/server/input/TbPenHaptic;->mReady:Z

    const/4 v0, 0x0

    .line 368
    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mInFlight:[Ljava/lang/Object;

    .line 369
    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {v1}, Ljava/util/ArrayDeque;->clear()V

    .line 370
    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mWantCon:[B

    .line 371
    iput-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mSentCon:[B

    return-void
.end method

.method private write(Ljava/util/UUID;Ljava/util/UUID;[B)V
    .locals 2

    .line 454
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    const/4 v1, 0x1

    new-array v1, v1, [I

    filled-new-array {p1, p2, p3, v1}, [Ljava/lang/Object;

    move-result-object p1

    invoke-virtual {v0, p1}, Ljava/util/ArrayDeque;->add(Ljava/lang/Object;)Z

    .line 455
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->pump()V

    return-void
.end method

.method private written(ZLjava/lang/String;)V
    .locals 6

    .line 479
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic;->mInFlight:[Ljava/lang/Object;

    const/4 v1, 0x0

    .line 480
    iput-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mInFlight:[Ljava/lang/Object;

    if-nez v0, :cond_0

    return-void

    .line 484
    :cond_0
    sget-object v2, Lcom/android/server/input/TbPenHaptic;->CHAR_CONTINUOUS:Ljava/util/UUID;

    const/4 v3, 0x1

    aget-object v4, v0, v3

    invoke-virtual {v2, v4}, Ljava/util/UUID;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-eqz p1, :cond_1

    if-eqz v2, :cond_3

    const/4 p1, 0x2

    .line 487
    aget-object p1, v0, p1

    check-cast p1, [B

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mSentCon:[B

    goto :goto_0

    :cond_1
    const/4 p1, 0x3

    .line 489
    aget-object p1, v0, p1

    check-cast p1, [I

    const/4 v4, 0x0

    aget v5, p1, v4

    add-int/2addr v5, v3

    aput v5, p1, v4

    const/4 p1, 0x5

    const-string v4, "TbPenHaptic"

    if-ge v5, p1, :cond_2

    .line 490
    aget-object p1, v0, v3

    invoke-static {p1}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object p1

    new-instance v1, Ljava/lang/StringBuilder;

    const-string v2, "write "

    invoke-direct {v1, v2}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v1, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, " failed ("

    invoke-virtual {v1, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, "), retrying"

    invoke-virtual {v1, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v4, p1}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    .line 491
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mQueue:Ljava/util/ArrayDeque;

    invoke-virtual {p1, v0}, Ljava/util/ArrayDeque;->addFirst(Ljava/lang/Object;)V

    .line 492
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic;->mHandler:Landroid/os/Handler;

    new-instance p2, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda2;

    invoke-direct {p2, p0}, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda2;-><init>(Lcom/android/server/input/TbPenHaptic;)V

    const-string p0, "retry"

    invoke-static {p0, p2}, Lcom/android/server/input/TbPenHaptic;->safe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    const-wide/16 v0, 0xc8

    invoke-virtual {p1, p0, v0, v1}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    return-void

    .line 495
    :cond_2
    aget-object p1, v0, v3

    invoke-static {p1}, Ljava/lang/String;->valueOf(Ljava/lang/Object;)Ljava/lang/String;

    move-result-object p1

    new-instance v0, Ljava/lang/StringBuilder;

    const-string v3, "giving up on "

    invoke-direct {v0, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, " ("

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string p1, ")"

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v4, p1}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;)I

    if-eqz v2, :cond_3

    .line 497
    iput-object v1, p0, Lcom/android/server/input/TbPenHaptic;->mSentCon:[B

    :cond_3
    :goto_0
    if-eqz v2, :cond_4

    .line 501
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->syncCon()V

    .line 503
    :cond_4
    invoke-direct {p0}, Lcom/android/server/input/TbPenHaptic;->pump()V

    return-void
.end method
