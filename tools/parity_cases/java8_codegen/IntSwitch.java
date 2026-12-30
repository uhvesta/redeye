class IntSwitch {
    static final int K = 1000;
    static int dense(int x) { switch (x) { case 0: return 10; case 1: return 11; case 2: return 12; case 4: return 14; default: return -1; } }
    static int sparse(int x) { switch (x) { case -1000000: return 1; case 0: return 2; case K: return 3; case Integer.MAX_VALUE: return 4; case Integer.MIN_VALUE: return 5; } return 0; }
    static String ch(char c) { switch (c) { case 'a': case 'e': return "vowel"; case '\n': return "nl"; case 0xffff: return "max"; default: return "other"; } }
    static int by(byte b) { switch (b) { case -128: return 1; case 127: return 2; default: return 3; } }
    static int box(Integer i) { switch (i) { case 1: return 1; case 2: return 4; default: return 9; } }
    static int loops(int n) {
        int s = 0;
        outer:
        for (int i = 0; i < n; i++) {
            switch (i % 4) { case 0: continue; case 1: s += 1; break; case 2: s += 100; default: if (i > 9) break outer; s += 10; }
            s += 1000;
        }
        return s;
    }
    static int scope(int x) { switch (x) { case 1: int y = 5; return y; case 2: y = 7; return y; default: { int z = 1; return z; } } }
    static int neg(int x) { switch (x) { case -2: return 1; case -1: return 2; case 1: return 3; } return 4; }

    public static void main(String[] args) {
        for (int i = -1; i < 6; i++) System.out.print(dense(i) + " " + neg(i - 2) + " ");
        System.out.println(sparse(-1000000) + sparse(0) * 10 + sparse(1000) * 100 + sparse(Integer.MAX_VALUE) * 1000 + sparse(Integer.MIN_VALUE) * 10000 + sparse(7));
        System.out.println(ch('a') + ch('b') + ch('\n') + ch('\uffff') + by((byte) -128) + by((byte) 127) + by((byte) 0) + box(2) + box(3));
        System.out.println(loops(20) + " " + scope(1) + scope(2) + scope(3));
    }
}
