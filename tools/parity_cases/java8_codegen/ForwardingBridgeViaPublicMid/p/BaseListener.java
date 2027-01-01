package p;

public abstract class BaseListener<T> {
    public void onHeaders(String headers) {}

    public void onMessage(T message) {}

    public void onClose(int status, String trailers) {}

    public void onReady() {}
}
