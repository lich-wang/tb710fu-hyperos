.class Lcom/android/server/input/TbPenHaptic$1;
.super Landroid/content/BroadcastReceiver;
.source "TbPenHaptic.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/android/server/input/TbPenHaptic;->init()V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/android/server/input/TbPenHaptic;


# direct methods
.method public static synthetic $r8$lambda$psDJrHGEXOg9dNwGCIJ6Y06CmTk(Lcom/android/server/input/TbPenHaptic$1;Landroid/content/Intent;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic$1;->lambda$onReceive$0(Landroid/content/Intent;)V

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

    .line 179
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-direct {p0}, Landroid/content/BroadcastReceiver;-><init>()V

    return-void
.end method

.method private synthetic lambda$onReceive$0(Landroid/content/Intent;)V
    .locals 3

    .line 183
    invoke-virtual {p1}, Landroid/content/Intent;->getAction()Ljava/lang/String;

    move-result-object v0

    .line 184
    const-string v1, "android.bluetooth.adapter.action.STATE_CHANGED"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :cond_0

    .line 185
    const-string v0, "android.bluetooth.adapter.extra.STATE"

    const/4 v1, -0x1

    invoke-virtual {p1, v0, v1}, Landroid/content/Intent;->getIntExtra(Ljava/lang/String;I)I

    move-result p1

    const/16 v0, 0xc

    if-eq p1, v0, :cond_3

    .line 186
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    const-string p1, "Bluetooth off"

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mrelease(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V

    return-void

    .line 190
    :cond_0
    const-string v1, "android.bluetooth.device.extra.DEVICE"

    const-class v2, Landroid/bluetooth/BluetoothDevice;

    invoke-virtual {p1, v1, v2}, Landroid/content/Intent;->getParcelableExtra(Ljava/lang/String;Ljava/lang/Class;)Ljava/lang/Object;

    move-result-object p1

    check-cast p1, Landroid/bluetooth/BluetoothDevice;

    .line 191
    const-string v1, "android.bluetooth.device.action.ACL_CONNECTED"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_1

    .line 192
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mconnect(Lcom/android/server/input/TbPenHaptic;Landroid/bluetooth/BluetoothDevice;)V

    return-void

    :cond_1
    if-eqz p1, :cond_3

    .line 194
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getAddress()Ljava/lang/String;

    move-result-object v0

    iget-object v1, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fgetmReconnectAddress(Lcom/android/server/input/TbPenHaptic;)Ljava/lang/String;

    move-result-object v1

    invoke-virtual {v0, v1}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_2

    .line 195
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mcancelReconnect(Lcom/android/server/input/TbPenHaptic;)V

    .line 197
    :cond_2
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothDevice;->getAddress()Ljava/lang/String;

    move-result-object p1

    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fgetmAddress(Lcom/android/server/input/TbPenHaptic;)Ljava/lang/String;

    move-result-object v0

    invoke-virtual {p1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result p1

    if-eqz p1, :cond_3

    .line 198
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$1;->this$0:Lcom/android/server/input/TbPenHaptic;

    const-string p1, "ACL disconnected"

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mrelease(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V

    :cond_3
    return-void
.end method


# virtual methods
.method public onReceive(Landroid/content/Context;Landroid/content/Intent;)V
    .locals 0

    .line 182
    new-instance p1, Lcom/android/server/input/TbPenHaptic$1$$ExternalSyntheticLambda0;

    invoke-direct {p1, p0, p2}, Lcom/android/server/input/TbPenHaptic$1$$ExternalSyntheticLambda0;-><init>(Lcom/android/server/input/TbPenHaptic$1;Landroid/content/Intent;)V

    const-string p0, "receiver"

    invoke-static {p0, p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$smsafe(Ljava/lang/String;Ljava/lang/Runnable;)Ljava/lang/Runnable;

    move-result-object p0

    .line 201
    invoke-interface {p0}, Ljava/lang/Runnable;->run()V

    return-void
.end method
