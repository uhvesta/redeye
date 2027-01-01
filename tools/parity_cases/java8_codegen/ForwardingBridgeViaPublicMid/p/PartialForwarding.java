package p;

abstract class PartialForwarding<T> extends BaseListener<T> {
    protected abstract BaseListener<?> delegate();

    @Override
    public void onHeaders(String headers) {
        delegate().onHeaders(headers);
    }

    @Override
    public void onClose(int status, String trailers) {
        delegate().onClose(status, trailers);
    }

    @Override
    public void onReady() {
        delegate().onReady();
    }

    @Override
    public String toString() {
        return "PartialForwarding:" + delegate();
    }
}
