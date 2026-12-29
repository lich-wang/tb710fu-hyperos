.class public final synthetic Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;
.super Ljava/lang/Object;
.source "D8$$SyntheticClass"

# interfaces
.implements Ljava/lang/Runnable;


# instance fields
.field public final synthetic f$0:Lcom/android/server/input/TbPenHaptic;

.field public final synthetic f$1:Landroid/bluetooth/BluetoothDevice;


# direct methods
.method public synthetic constructor <init>(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V
    .locals 0

    .line 0
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;->f$0:Lcom/android/server/input/TbPenHaptic;

    iput-object p2, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;->f$1:Landroid/bluetooth/BluetoothDevice;

    return-void
.end method


# virtual methods
.method public final run()V
    .locals 1

    .line 0
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;->f$0:Lcom/android/server/input/TbPenHaptic;

    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$$ExternalSyntheticLambda0;->f$1:Landroid/bluetooth/BluetoothDevice;

    invoke-static {v0, p0}, Lcom/android/server/input/TbPenHaptic;->$r8$lambda$g3c6rF6CuE9xpl3074yx6JOE8Gg(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V

    return-void
.end method
