.class public final synthetic Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;
.super Ljava/lang/Object;
.source "D8$$SyntheticClass"

# interfaces
.implements Ljava/lang/Runnable;


# instance fields
.field public final synthetic f$0:Lcom/android/server/input/TbPenHaptic$3;

.field public final synthetic f$1:Landroid/bluetooth/BluetoothGatt;

.field public final synthetic f$2:I

.field public final synthetic f$3:Landroid/bluetooth/BluetoothGattCharacteristic;


# direct methods
.method public synthetic constructor <init>(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;ILandroid/bluetooth/BluetoothGattCharacteristic;)V
    .locals 0

    .line 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$0:Lcom/android/server/input/TbPenHaptic$3;

    iput-object p2, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$1:Landroid/bluetooth/BluetoothGatt;

    iput p3, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$2:I

    iput-object p4, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$3:Landroid/bluetooth/BluetoothGattCharacteristic;

    return-void
.end method


# virtual methods
.method public final run()V
    .locals 3

    .line 0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$0:Lcom/android/server/input/TbPenHaptic$3;

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$1:Landroid/bluetooth/BluetoothGatt;

    iget v2, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$2:I

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda0;->f$3:Landroid/bluetooth/BluetoothGattCharacteristic;

    invoke-static {v0, v1, v2, p0}, Lcom/android/server/input/TbPenHaptic$3;->$r8$lambda$b-ckYVKsQ_LSOvdzektTRb7lhHo(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;ILandroid/bluetooth/BluetoothGattCharacteristic;)V

    return-void
.end method
