.class public final synthetic Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;
.super Ljava/lang/Object;
.source "D8$$SyntheticClass"

# interfaces
.implements Ljava/lang/Runnable;


# instance fields
.field public final synthetic f$0:Lcom/android/server/input/TbPenHaptic;

.field public final synthetic f$1:Landroid/bluetooth/BluetoothGatt;


# direct methods
.method public synthetic constructor <init>(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothGatt;)V
    .locals 0

    .line 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;->f$0:Lcom/android/server/input/TbPenHaptic;

    iput-object p2, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;->f$1:Landroid/bluetooth/BluetoothGatt;

    return-void
.end method


# virtual methods
.method public final run()V
    .locals 1

    .line 0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;->f$0:Lcom/android/server/input/TbPenHaptic;

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda1;->f$1:Landroid/bluetooth/BluetoothGatt;

    invoke-static {v0, p0}, Lcom/android/server/input/TbPenHaptic;->$r8$lambda$WSWw1px7FCYkp1fpwFswPhnBGek(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothGatt;)V

    return-void
.end method
