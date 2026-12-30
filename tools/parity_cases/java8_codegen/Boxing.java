import java.util.*;

class Boxing {
    static Integer nul; static Object box(Object o) { return o.getClass().getSimpleName(); } static long prim(long l) { return l; }
    static Character next(char c) { return ++c; } static int un(Integer i) { return i; }
    public static void main(String[] args) {
        Integer a = 127, b = 127, c = 1000, d = 1000; System.out.println((a == b) + " " + c.equals(d) + " " + (c <= d && c >= d) + " " + (c == 1000));
        System.out.println(box(1) + "" + box(1L) + box(1f) + box(1.0) + box('c') + box(true) + box((byte) 1) + box((short) 1));
        Byte by = 5; Short sh = 6; Character ch = 'a'; Long l = 5L; Double dd = 1.0 * a; Float f = 2f; System.out.println(by + sh + ch + l + dd + f);
        System.out.println(prim(a) + prim(ch) + un(5) + next('a')); int i = ch; long w = a; double x = f; System.out.println(i + w + x);
        try { int z = nul; } catch (NullPointerException e) { System.out.println("npe"); }
        Object o = 5; int back = (int) o; System.out.println(back + (Integer) o + (char) (Object) 'c' * 0 == 0 ? "" : "cast");
    }
    static { try { Object o = 5L; int bad = (int) o; } catch (ClassCastException e) { System.out.println("cce"); }
        List<Long> ll = new ArrayList<>(); ll.add(1L); ll.add((long) 2); long s = 0; for (long v : ll) s += v; System.out.println(s + ll.get(0));
        Map<Character, Integer> m = new TreeMap<>(); for (char c : "hello".toCharArray()) { Integer n = m.get(c); m.put(c, n == null ? 1 : n + 1); } System.out.println(m);
        m.merge('h', 1, Integer::sum); int v = m.get('h'); System.out.println(v); Integer q = 3; q = -q; q = ~q; System.out.println(q); if (q > 1 && q != 3) System.out.println(q % 2); switch (q) { case 2: System.out.println("two"); } int[] arr = {1, 2, 3}; System.out.println(arr[q]); }
}
