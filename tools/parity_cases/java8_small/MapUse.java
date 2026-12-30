class MapUse {
    public static void main(String[] args) {
        java.util.Map<String, Integer> m = new java.util.HashMap<>();
        m.put("a", 1);
        int v = m.get("a") + 1;
        System.out.println(v);
        m.put("a", m.get("a") + 5);
        System.out.println(m);
    }
}
