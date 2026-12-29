.class public final synthetic Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;
.super Ljava/lang/Object;
.source "D8$$SyntheticClass"

# interfaces
.implements Ljava/lang/Runnable;


# instance fields
.field public final synthetic f$0:Lcom/android/server/input/TbPenHaptic$3;

.field public final synthetic f$1:Landroid/bluetooth/BluetoothGatt;

.field public final synthetic f$2:I


# direct methods
.method public synthetic constructor <init>(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;I)V
    .locals 0

    .line 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;->f$0:Lcom/android/server/input/TbPenHaptic$3;

    iput-object p2, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;->f$1:Landroid/bluetooth/BluetoothGatt;

    iput p3, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;->f$2:I

    return-void
.end method


# virtual methods
.method public final run()V
    .locals 2

    .line 0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;->f$0:Lcom/android/server/input/TbPenHaptic$3;

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;->f$1:Landroid/bluetooth/BluetoothGatt;

    iget p0, p0, Lcom/android/server/input/TbPenHaptic$3$$ExternalSyntheticLambda1;->f$2:I

    invoke-static {v0, v1, p0}, Lcom/android/server/input/TbPenHaptic$3;->$r8$lambda$F_eciRf4QGfdMTp2v59Trr5brgM(Lcom/android/server/input/TbPenHaptic$3;Landroid/bluetooth/BluetoothGatt;I)V

    return-void
.end method
