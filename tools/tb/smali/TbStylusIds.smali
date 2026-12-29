.class public final Lcom/android/server/input/TbStylusIds;
.super Ljava/lang/Object;
.source "TbStylusIds.java"

# TB710FU (tb710fu-hyperos stylusids.py): the Xiaomi system knows a stylus only by InputDevice.isXiaomiStylus(),
# a fixed list of Xiaomi vendor / product IDs (framework.jar). The Lenovo Tab Pen Plus (Bluetooth LE HID, vendor 0x17ef,
# product 0x617f) is not on it, so Settings "Stylus and keyboard" says no pen is connected. Called at the start of
# InputManagerService.notifyInputDevicesChanged(InputDevice[]), i.e. before system_server keeps the new device list
# that it hands to every app: the Lenovo pen's devices get the IDs of the Redmi Smart Pen (vendor 0x22, product
# 0x4e83, isXiaomiStylus() = 4; Settings then draws the plain one-rocker pen, not the three-key Focus Pen). Only
# these Java objects change; the native input reader keeps the real IDs, so the Lenovo key layout
# (Vendor_17ef_Product_617f.kl) still applies. Never throws.


# direct methods
.method private constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method public static mark([Landroid/view/InputDevice;)V
    .locals 8
    .param p0, "devices"    # [Landroid/view/InputDevice;

    if-nez p0, :cond_have

    return-void

    :cond_have
    :try_start_0
    const-class v0, Landroid/view/InputDevice;

    const-string v1, "mVendorId"

    invoke-virtual {v0, v1}, Ljava/lang/Class;->getDeclaredField(Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object v1

    const/4 v3, 0x1

    invoke-virtual {v1, v3}, Ljava/lang/reflect/Field;->setAccessible(Z)V

    const-string v2, "mProductId"

    invoke-virtual {v0, v2}, Ljava/lang/Class;->getDeclaredField(Ljava/lang/String;)Ljava/lang/reflect/Field;

    move-result-object v2

    invoke-virtual {v2, v3}, Ljava/lang/reflect/Field;->setAccessible(Z)V

    array-length v3, p0

    const/4 v4, 0x0

    :goto_loop
    if-ge v4, v3, :cond_done

    aget-object v5, p0, v4

    if-eqz v5, :cond_next

    invoke-virtual {v5}, Landroid/view/InputDevice;->getVendorId()I

    move-result v6

    const/16 v7, 0x17ef

    if-ne v6, v7, :cond_next

    invoke-virtual {v5}, Landroid/view/InputDevice;->getProductId()I

    move-result v6

    const/16 v7, 0x617f

    if-ne v6, v7, :cond_next

    const/16 v7, 0x22

    invoke-virtual {v1, v5, v7}, Ljava/lang/reflect/Field;->setInt(Ljava/lang/Object;I)V

    const/16 v7, 0x4e83

    invoke-virtual {v2, v5, v7}, Ljava/lang/reflect/Field;->setInt(Ljava/lang/Object;I)V

    const-string v6, "TbStylusIds"

    new-instance v7, Ljava/lang/StringBuilder;

    invoke-direct {v7}, Ljava/lang/StringBuilder;-><init>()V

    const-string v0, "Lenovo pen as Xiaomi stylus: "

    invoke-virtual {v7, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v5}, Landroid/view/InputDevice;->getName()Ljava/lang/String;

    move-result-object v0

    invoke-virtual {v7, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v7}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v7

    invoke-static {v6, v7}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    :cond_next
    add-int/lit8 v4, v4, 0x1

    goto :goto_loop

    :cond_done
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    return-void

    :catch_0
    move-exception v0

    const-string v1, "TbStylusIds"

    const-string v2, "cannot set the Lenovo pen IDs"

    invoke-static {v1, v2, v0}, Landroid/util/Slog;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void
.end method
