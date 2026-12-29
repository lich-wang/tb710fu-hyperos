.class Lcom/android/server/input/TbPenHaptic$2;
.super Landroid/os/UEventObserver;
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
.method public static synthetic $r8$lambda$Q3d8PKv8hyR1TnWPpGmA-1CfaTI(Lcom/android/server/input/TbPenHaptic$2;Ljava/lang/String;)V
    .locals 0

    invoke-direct {p0, p1}, Lcom/android/server/input/TbPenHaptic$2;->lambda$onUEvent$0(Ljava/lang/String;)V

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

    .line 204
    iput-object p1, p0, Lcom/android/server/input/TbPenHaptic$2;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-direct {p0}, Landroid/os/UEventObserver;-><init>()V

    return-void
.end method

.method private synthetic lambda$onUEvent$0(Ljava/lang/String;)V
    .locals 2

    .line 210
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$2;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {v0, p1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$fputmTouchMode(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;)V

    .line 211
    new-instance v0, Ljava/lang/StringBuilder;

    const-string v1, "touch mode "

    invoke-direct {v0, v1}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v0}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    const-string v0, "TbPenHaptic"

    invoke-static {v0, p1}, Landroid/util/Slog;->d(Ljava/lang/String;Ljava/lang/String;)I

    .line 212
    iget-object p0, p0, Lcom/android/server/input/TbPenHaptic$2;->this$0:Lcom/android/server/input/TbPenHaptic;

    invoke-static {p0}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$msendTouchMode(Lcom/android/server/input/TbPenHaptic;)V

    return-void
.end method


# virtual methods
.method public onUEvent(Landroid/os/UEventObserver$UEvent;)V
    .locals 2

    .line 207
    const-string v0, "TYPE"

    invoke-virtual {p1, v0}, Landroid/os/UEventObserver$UEvent;->get(Ljava/lang/String;)Ljava/lang/String;

    move-result-object v0

    const-string v1, "TP"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_0

    .line 208
    const-string v0, "TOUCH_INFORMATION"

    invoke-virtual {p1, v0}, Landroid/os/UEventObserver$UEvent;->get(Ljava/lang/String;)Ljava/lang/String;

    move-result-object p1

    .line 209
    iget-object v0, p0, Lcom/android/server/input/TbPenHaptic$2;->this$0:Lcom/android/server/input/TbPenHaptic;

    new-instance v1, Lcom/android/server/input/TbPenHaptic$2$$ExternalSyntheticLambda0;

    invoke-direct {v1, p0, p1}, Lcom/android/server/input/TbPenHaptic$2$$ExternalSyntheticLambda0;-><init>(Lcom/android/server/input/TbPenHaptic$2;Ljava/lang/String;)V

    const-string p0, "touch mode"

    invoke-static {v0, p0, v1}, Lcom/android/server/input/TbPenHaptic;->-$$Nest$mpost(Lcom/android/server/input/TbPenHaptic;Ljava/lang/String;Ljava/lang/Runnable;)V

    :cond_0
    return-void
.end method
