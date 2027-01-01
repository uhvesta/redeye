package p;

public abstract class Forwarding<T> extends PartialForwarding<T> {
    @Override
    protected abstract BaseListener<T> delegate();

    @Override
    public void onMessage(T message) {
        delegate().onMessage(message);
    }

    public abstract static class SimpleForwarding<T> extends Forwarding<T> {
        private final BaseListener<T> delegate;

        protected SimpleForwarding(BaseListener<T> delegate) {
            this.delegate = delegate;
        }

        @Override
        protected BaseListener<T> delegate() {
            return delegate;
        }
    }

    // Variant where the intermediate public class overrides one of the
    // package-private superclass's public methods.
    public abstract static class PartialOverride<T> extends PartialForwarding<T> {
        @Override
        protected abstract BaseListener<T> delegate();

        @Override
        public void onReady() {
            delegate().onReady();
        }
    }

    public abstract static class SimplePartialOverride<T> extends PartialOverride<T> {
        private final BaseListener<T> delegate;

        protected SimplePartialOverride(BaseListener<T> delegate) {
            this.delegate = delegate;
        }

        @Override
        protected BaseListener<T> delegate() {
            return delegate;
        }
    }

    public static void main(String[] args) {
        final StringBuilder sb = new StringBuilder();
        BaseListener<String> leaf = new BaseListener<String>() {
            @Override
            public void onHeaders(String headers) {
                sb.append("H:").append(headers).append(";");
            }

            @Override
            public void onMessage(String message) {
                sb.append("M:").append(message).append(";");
            }

            @Override
            public void onClose(int status, String trailers) {
                sb.append("C:").append(status).append(":").append(trailers).append(";");
            }

            @Override
            public void onReady() {
                sb.append("R;");
            }

            @Override
            public String toString() {
                return "leaf";
            }
        };

        SimpleForwarding<String> f = new SimpleForwarding<String>(leaf) {};
        f.onHeaders("h");
        f.onMessage("m");
        f.onClose(0, "t");
        f.onReady();
        System.out.println(sb.toString() + f.toString());

        SimplePartialOverride<String> g = new SimplePartialOverride<String>(leaf) {};
        g.onHeaders("h2");
        g.onReady();
        System.out.println(sb.toString() + g.toString());
    }
}
