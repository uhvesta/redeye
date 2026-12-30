class IndyConcat {
    static int n; static int t(int k) { n = n * 10 + k; return k; }
    static class Bad { public String toString() { return null; } }
    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder("a"); String s = "" + sb + sb.append("b"); System.out.println(s);
        System.out.println("" + t(1) + t(2) + "\u0001" + t(3) + n); System.out.println("x" + new Bad() + 'c' + 1.0f + (Object) null + new char[0].length); String e = "q"; e += e + e; System.out.println(e); final String k = "K"; System.out.println(k + 1 + e + k);
    }
}
