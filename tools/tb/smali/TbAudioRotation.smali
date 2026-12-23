.class public final Lcom/android/server/audio/TbAudioRotation;
.super Ljava/lang/Object;
.source "TbAudioRotation.java"

# TB710FU (tb710fu-hyperos audiorotation.py): the Lenovo audio HAL lays the stereo signal out on the four speakers by
# the screen orientation it gets as "screen_rotation=<degrees>". The Lenovo stock AudioService sends it from
# RotationHelper.publishRotationEx with this mapping (display rotation 0 -> 270, 1 -> 0, 2 -> 90, 3 -> 180), next to
# the AOSP "rotation=" of publishRotation; the Xiaomi AudioService only has the AOSP part. Called at the start of
# RotationHelper.publishRotation(int), i.e. whenever the display rotation changes while rotation monitoring is on.


# direct methods
.method private constructor <init>()V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method public static publish(I)V
    .locals 2
    .param p0, "rotation"    # I

    :try_start_0
    packed-switch p0, :pswitch_data_0

    return-void

    :pswitch_0
    const-string v0, "screen_rotation=270"

    goto :goto_0

    :pswitch_1
    const-string v0, "screen_rotation=0"

    goto :goto_0

    :pswitch_2
    const-string v0, "screen_rotation=90"

    goto :goto_0

    :pswitch_3
    const-string v0, "screen_rotation=180"

    :goto_0
    const-string v1, "AudioService.RotationHelper"

    invoke-static {v1, v0}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    invoke-static {v0}, Landroid/media/AudioSystem;->setParameters(Ljava/lang/String;)I
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return-void

    :catchall_0
    move-exception v0

    const-string v1, "AudioService.RotationHelper"

    invoke-static {v1, v1, v0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void

    :pswitch_data_0
    .packed-switch 0x0
        :pswitch_0
        :pswitch_1
        :pswitch_2
        :pswitch_3
    .end packed-switch
.end method
