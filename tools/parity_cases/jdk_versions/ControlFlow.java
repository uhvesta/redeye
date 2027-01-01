import java.io.*;

class ControlFlow {
    final Object lock = new Object();

    int syncMethod(int x) {
        synchronized (lock) {
            if (x == 0) return 1;
            return x + 2;
        }
    }

    static int twr(InputStream in, OutputStream out) throws IOException {
        try (InputStream r = in; OutputStream w = out) {
            int c = r.read();
            if (c >= 0) w.write(c);
            return c;
        }
    }

    static int twrExisting(AutoCloseable c) throws Exception {
        try (c) {
            return 1;
        }
    }

    static void checkAssert(int x) {
        assert x > 0;
        assert x < 100 : "bad " + x;
        assert true;
    }

    static int finallyLoop(int n) {
        int s = 0;
        for (int i = 0; i < n; i++) {
            try {
                if (i == 3) break;
                if (i == 1) continue;
                s += i;
            } finally {
                s++;
            }
        }
        return s;
    }

    static int finallyOverride() {
        try {
            return 1;
        } finally {
            return 2;
        }
    }

    public static void main(String[] args) throws Exception {
        ControlFlow cf = new ControlFlow();
        checkAssert(5);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        int c = twr(new ByteArrayInputStream(new byte[] { 42 }), out);
        System.out.println(cf.syncMethod(2) + "," + c + "," + twrExisting(() -> { })
                + "," + finallyLoop(5) + "," + finallyOverride());
    }
}
