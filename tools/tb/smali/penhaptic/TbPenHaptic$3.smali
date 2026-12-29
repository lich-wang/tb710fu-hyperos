.class Lcom/android/server/input/TbPenHaptic$3;
.super Landroid/bluetooth/BluetoothGattCallback;
.source "TbPenHaptic.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/android/server/input/TbPenHaptic;->connect(Landroid/bluetooth/BluetoothDevice;)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/android/server/input/TbPenHaptic;


# direct methods
.method public static synthetic $r8$lambda$ED-7S0lYmuq7a-BPeabsHLamPZg(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;II)V
    .locals 0

    invoke-direct {p0, p1, p2, p3}, Lcom/android/server/input/TbPenHaptic$3;->lambda$onConnectionStateChange$0(Landroid/bluetooth/BluetoothGatt;II)V

    return-void
.end method

.method public static synthetic $r8$lambda$F_eciRf4QGfdMTp2v59Trr5brgM(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;I)V
    .locals 0

    invoke-direct {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic$3;->lambda$onServicesDiscovered$0(Landroid/bluetooth/BluetoothGatt;I)V

    return-void
.end method

.method public static synthetic $r8$lambda$x_c0xicltth04jz78ToP8hAt3M4(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;I)V
    .locals 0

    invoke-direct {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic$3;->lambda$onCharacteristicWrite$0(Landroid/bluetooth/BluetoothGatt;I)V

    return-void
.end method

.method constructor <init>(Lcom/android/server/input/TbPenHaptic;)V
    .locals 0
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010
        }
        names = {
            null
        }
    .end annotation

    .line 264
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-direct {p0}, Landroid/bluetooth/BluetoothGattCallback;-><init>()V

    return-void
.end method

.method private synthetic lambda$onCharacteristicWrite$0(Landroid/bluetooth/BluetoothGatt;I)V
    .locals 2

    .line 298
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fgetmGatt(Lcom/android/server/input/TbPenHaptic;)Landroid/bluetooth/BluetoothGatt;

    move-result-object v0

    if-ne p1, v0, :cond_1

    .line 299
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    if-nez p2, :cond_0

    const/4 p1, 0x1

    goto :goto_0

    :cond_0
    const/4 p1, 0x0

    :goto_0
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "status "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p2

    invoke-static {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mwritten(Lcom/android/server/input/TbPenHaptic;ZLjava/lang/String;)V

    :cond_1
    return-void
.end method

.method private synthetic lambda$onConnectionStateChange$0(Landroid/bluetooth/BluetoothGatt;II)V
    .locals 2

    .line 268
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fgetmGatt(Lcom/android/server/input/TbPenHaptic;)Landroid/bluetooth/BluetoothGatt;

    move-result-object v0

    if-eq p1, v0, :cond_0

    goto :goto_0

    .line 271
    :cond_0
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "gatt state "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p2}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    const-string v1, " status "

    invoke-virtual {v0, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0, p3}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v0

    const-string v1, "TbPenHaptic"

    invoke-static {v1, v0}, Landroid/util/Slog;->d(Ljava/lang/String;Ljava/lang/String;)I

    const/4 v0, 0x2

    if-ne p2, v0, :cond_1

    .line 273
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->discoverServices()Z

    return-void

    :cond_1
    if-nez p2, :cond_2

    .line 275
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$munready(Lcom/android/server/input/TbPenHaptic;)V

    if-eqz p3, :cond_2

    .line 278
    iget-object p1, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fgetmDevice(Lcom/android/server/input/TbPenHaptic;)Landroid/bluetooth/BluetoothDevice;

    move-result-object p1

    .line 279
    iget-object p2, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "GATT error "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p3}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p3

    invoke-static {p2, p3}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mrelease(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V

    .line 280
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mscheduleReconnect(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V

    :cond_2
    :goto_0
    return-void
.end method

.method private synthetic lambda$onServicesDiscovered$0(Landroid/bluetooth/BluetoothGatt;I)V
    .locals 1

    .line 289
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fgetmGatt(Lcom/android/server/input/TbPenHaptic;)Landroid/bluetooth/BluetoothGatt;

    move-result-object v0

    if-ne p1, v0, :cond_0

    .line 290
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {p0, p1, p2}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mready(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothGatt;I)V

    :cond_0
    return-void
.end method


# virtual methods
.method public onCharacteristicWrite(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;I)V
    .locals 1

    .line 297
    iget-object p2, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    new-instance v0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;

    invoke-direct {v0, p0, p1, p3}, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;-><init>(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;I)V

    const-string p0, "written"

    invoke-static {p2, p0, v0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mpost(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;Ljava/lang/Runnable;)V

    return-void
.end method

.method public onConnectionStateChange(Landroid/bluetooth/BluetoothGatt;II)V
    .locals 2

    .line 267
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    new-instance v1, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda2;

    invoke-direct {v1, p0, p1, p3, p2}, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda2;-><init>(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;II)V

    const-string p0, "state"

    invoke-static {v0, p0, v1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mpost(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;Ljava/lang/Runnable;)V

    return-void
.end method

.method public onServicesDiscovered(Landroid/bluetooth/BluetoothGatt;I)V
    .locals 2

    .line 288
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3;->this$0:Lcom/android/server/input/TbPenHaptic;

    new-instance v1, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;

    invoke-direct {v1, p0, p1, p2}, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;-><init>(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;I)V

    const-string p0, "services"

    invoke-static {v0, p0, v1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mpost(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;Ljava/lang/Runnable;)V

    return-void
.end method
