import java.util.*;

class Var {
    public static void main(String[] args) {
        var i = 1; var l = 2L; var s = "str"; var list = new ArrayList<Map<String, Integer>>(); list.add(new HashMap<>(Map.of("k", 4)));
        for (var m : list) for (var e : m.entrySet()) System.out.println(e.getKey().length() + e.getValue());
        for (var k = 0; k < 2; k++) i += k; System.out.println(i + l + s.charAt(0));
        var anon = new Object() { int x = 5; int dbl() { return x * 2; } }; anon.x++; System.out.println(anon.dbl());
        var arr = new int[] {1, 2}; arr[0] += 5; System.out.println(arr[0]); var mixed = List.of(1, "a", 2.0); for (var o : mixed) System.out.print(o + " "); System.out.println();
        var tern = args.length == 0 ? 1 : 'c'; System.out.println(tern); var c = 'x'; c++; System.out.println(c); var b = (byte) 1; b += 5; System.out.println(b);
        var inter = args.length == 0 ? new ArrayList<String>() : new LinkedList<String>(); inter.add("z"); System.out.println(inter.get(0)); var var = "var"; System.out.println(var);
        try (var sc = new Scanner("7")) { var n = sc.nextInt(); System.out.println(n); }
        Runnable r = () -> { var z = s + l; System.out.println(z); }; r.run();
    }
}
