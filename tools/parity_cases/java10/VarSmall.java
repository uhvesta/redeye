class VarSmall {
    public static void main(String[] args) {
        var x = 1;
        var s = "s";
        var l = new java.util.ArrayList<String>();
        l.add(s);
        for (var e : l) System.out.println(e.length() + x);
    }
}
