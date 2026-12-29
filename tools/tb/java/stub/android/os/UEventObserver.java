package android.os;
public abstract class UEventObserver {
  public final void startObserving(String m) {}
  public abstract void onUEvent(UEvent e);
  public static final class UEvent { public String get(String k) { return null; } }
}
