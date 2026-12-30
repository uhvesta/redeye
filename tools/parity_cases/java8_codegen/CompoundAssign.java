class CompoundAssign {
    static int calls;
    static int[] arr = {1, 2, 3};
    static int[] a() { calls++; return arr; }
    static int ix() { calls += 10; return 1; }
    byte b = 10; short s = 10; char c = 'a'; long l = 10; float f = 10; double d = 10; Integer boxed = 5; String str = "s"; boolean z = true; Character ch = 'x'; Long bl = 7L;
    static CompoundAssign inst = new CompoundAssign();
    static CompoundAssign me() { calls += 100; return inst; }

    public static void main(String[] args) {
        byte b = 10;
        b += 300; System.out.println(b);
        b *= 1.5; System.out.println(b);
        b >>>= 1; System.out.println(b);
        b++; b--; --b; System.out.println(b);
        char c = 'a';
        c += 1; System.out.println(c);
        c++; System.out.println(c); System.out.println(c++ + 1);
        short s = Short.MAX_VALUE;
        s++; System.out.println(s);
        int i = 5;
        i += 3.7; System.out.println(i);
        i -= 'a'; System.out.println(i);
        i <<= 33L; System.out.println(i);
        i += 100000; i += -5; i -= 40000; System.out.println(i);
        long l = 1;
        l <<= 40; l |= 5; l ^= 1; System.out.println(l);
        l += 0.5f; System.out.println(l);
        float f = 1; f += 1e10; System.out.println(f); f--; double d = 5; d %= 3; d++; System.out.println(d + f);
        a()[ix()] += 5; System.out.println(arr[1] + " " + calls);
        a()[ix()]++; System.out.println(arr[1] + " " + calls);
        System.out.println(a()[ix()]-- + " " + --a()[ix()] + " " + calls);
        me().b += 5; me().b++; me().s -= 1; me().c += 2; me().l *= 3; me().d /= 4; me().f -= 1;
        System.out.println(inst.b + " " + inst.s + " " + inst.c + " " + inst.l + " " + inst.d + " " + inst.f + " " + calls);
        me().boxed += 2; me().boxed++; int old = me().boxed++; ++me().boxed; me().ch++; me().bl += 1;
        System.out.println(inst.boxed + " " + old + " " + inst.ch + inst.bl + " " + calls);
        me().str += 1 + 2; me().str += 'c'; me().str += null; System.out.println(inst.str + calls);
        boolean z = true; z &= false; z |= true; z ^= true; System.out.println(z);
        Object o = "o"; o += "p"; System.out.println(o);
        String[] sa = {"x", null}; sa[0] += "y"; sa[1] += 1; System.out.println(sa[0] + sa[1]);
        Integer bi = 127; bi++; System.out.println(bi); Integer same = bi; bi += 1; System.out.println(same + " " + bi);
        byte[] ba = {1}; ba[0] += 200; ba[0]++; ba[0] <<= 1; System.out.println(ba[0]);
        long[] la = {1}; la[0]++; la[0] += 5; System.out.println(la[0]++ + la[0]);
        int x, y, w; x = y = w = 3; x += y -= w *= 2; System.out.println(x + " " + y + " " + w);
        int k = 1; k = k++ + ++k; System.out.println(k);
        int p = 2; p += p++ * p--; System.out.println(p);
    }
}
