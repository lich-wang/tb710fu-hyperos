.class public final Lcom/android/server/display/mode/TbPenRefreshRate;
.super Ljava/lang/Object;
.source "TbPenRefreshRate.java"

# interfaces
.implements Ljava/lang/Runnable;

# Pen-safe refresh rate cap (#160, tools/tb/penrate.py). onStylus runs on the input reader thread and only re-posts
# two callbacks; run() works on BackgroundThread, the only thread touching sLocked.


# static fields
.field private static sApply:Lcom/android/server/display/mode/TbPenRefreshRate;

.field private static sContext:Landroid/content/Context;

.field private static sHandler:Landroid/os/Handler;

.field private static sLocked:F

.field private static sRelease:Lcom/android/server/display/mode/TbPenRefreshRate;


# instance fields
.field private final mApply:Z


# direct methods
.method private constructor <init>(Z)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-boolean p1, p0, Lcom/android/server/display/mode/TbPenRefreshRate;->mApply:Z

    return-void
.end method

.method public static onStylus(Landroid/content/Context;)V
    .locals 4

    const-class v0, Lcom/android/server/display/mode/TbPenRefreshRate;

    monitor-enter v0

    :try_start_0
    sget-object v1, Lcom/android/server/display/mode/TbPenRefreshRate;->sHandler:Landroid/os/Handler;

    if-nez v1, :cond_init

    invoke-static {}, Lcom/android/internal/os/BackgroundThread;->getHandler()Landroid/os/Handler;

    move-result-object v1

    sput-object v1, Lcom/android/server/display/mode/TbPenRefreshRate;->sHandler:Landroid/os/Handler;

    sput-object p0, Lcom/android/server/display/mode/TbPenRefreshRate;->sContext:Landroid/content/Context;

    new-instance v2, Lcom/android/server/display/mode/TbPenRefreshRate;

    const/4 v3, 0x1

    invoke-direct {v2, v3}, Lcom/android/server/display/mode/TbPenRefreshRate;-><init>(Z)V

    sput-object v2, Lcom/android/server/display/mode/TbPenRefreshRate;->sApply:Lcom/android/server/display/mode/TbPenRefreshRate;

    new-instance v2, Lcom/android/server/display/mode/TbPenRefreshRate;

    const/4 v3, 0x0

    invoke-direct {v2, v3}, Lcom/android/server/display/mode/TbPenRefreshRate;-><init>(Z)V

    sput-object v2, Lcom/android/server/display/mode/TbPenRefreshRate;->sRelease:Lcom/android/server/display/mode/TbPenRefreshRate;

    :cond_init
    sget-object v2, Lcom/android/server/display/mode/TbPenRefreshRate;->sRelease:Lcom/android/server/display/mode/TbPenRefreshRate;

    invoke-virtual {v1, v2}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    # every gesture re-reads the setting (it may have changed); run() only calls Xiaomi when the cap changes
    sget-object v3, Lcom/android/server/display/mode/TbPenRefreshRate;->sApply:Lcom/android/server/display/mode/TbPenRefreshRate;

    invoke-virtual {v1, v3}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    invoke-virtual {v1, v3}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    const-wide/16 v2, 0x1388    # 5000 ms after the last pen gesture

    sget-object p0, Lcom/android/server/display/mode/TbPenRefreshRate;->sRelease:Lcom/android/server/display/mode/TbPenRefreshRate;

    invoke-virtual {v1, p0, v2, v3}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    monitor-exit v0
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    return-void

    :catchall_0
    move-exception v1

    :try_start_1
    monitor-exit v0
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_0

    throw v1
.end method


# virtual methods
.method public run()V
    .locals 5

    iget-boolean v0, p0, Lcom/android/server/display/mode/TbPenRefreshRate;->mApply:Z

    const/4 v1, 0x0

    if-eqz v0, :cond_release

    sget-object v2, Lcom/android/server/display/mode/TbPenRefreshRate;->sContext:Landroid/content/Context;

    invoke-virtual {v2}, Landroid/content/Context;->getContentResolver()Landroid/content/ContentResolver;

    move-result-object v2

    const-string v3, "user_refresh_rate"

    const/high16 v4, -0x40800000    # -1.0f

    invoke-static {v2, v3, v4}, Landroid/provider/Settings$Secure;->getFloat(Landroid/content/ContentResolver;Ljava/lang/String;F)F

    move-result v2

    # pen-safe rates are 60 and 120: a user rate strictly between them (90) falls back to 60, anything else to 120
    const/high16 v1, 0x42f00000    # 120.0f

    const v3, 0x42740000    # 61.0f

    cmpl-float v4, v2, v3

    if-lez v4, :cond_lock

    const v3, 0x42ee0000    # 119.0f

    cmpg-float v4, v2, v3

    if-gez v4, :cond_lock

    const/high16 v1, 0x42700000    # 60.0f

    goto :cond_lock

    :cond_release
    const-class v2, Lcom/android/server/display/mode/TbPenRefreshRate;

    monitor-enter v2

    :try_start_0
    sget-object v3, Lcom/android/server/display/mode/TbPenRefreshRate;->sHandler:Landroid/os/Handler;

    sget-object v4, Lcom/android/server/display/mode/TbPenRefreshRate;->sRelease:Lcom/android/server/display/mode/TbPenRefreshRate;

    invoke-virtual {v3, v4}, Landroid/os/Handler;->hasCallbacks(Ljava/lang/Runnable;)Z

    move-result v3

    monitor-exit v2
    :try_end_0
    .catchall {:try_start_0 .. :try_end_0} :catchall_0

    # a newer pen gesture re-armed the release: keep the cap
    if-nez v3, :cond_done

    :cond_lock
    sget v2, Lcom/android/server/display/mode/TbPenRefreshRate;->sLocked:F

    cmpl-float v2, v2, v1

    if-eqz v2, :cond_done

    sput v1, Lcom/android/server/display/mode/TbPenRefreshRate;->sLocked:F

    const-string v2, "TbPenRefreshRate"

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    const-string v4, "pen: max refresh rate "

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3, v1}, Ljava/lang/StringBuilder;->append(F)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    invoke-static {v2, v3}, Landroid/util/Slog;->i(Ljava/lang/String;Ljava/lang/String;)I

    invoke-static {}, Lcom/android/server/display/mode/DisplayModeDirectorStub;->getInstance()Lcom/android/server/display/mode/DisplayModeDirectorStub;

    move-result-object v2

    invoke-interface {v2, v1}, Lcom/android/server/display/mode/DisplayModeDirectorStub;->setLockedMaxRefreshRate(F)V

    :cond_done
    return-void

    :catchall_0
    move-exception v0

    :try_start_1
    monitor-exit v2
    :try_end_1
    .catchall {:try_start_1 .. :try_end_1} :catchall_0

    throw v0
.end method
