class BridgeCompareTo {
    static class V implements Comparable<V> { int v; V(int v) { this.v = v; } public int compareTo(V o) { return v - o.v; } }

    public static void main(String[] args) {
        System.out.println(java.util.Collections.max(java.util.Arrays.asList(new V(1), new V(3))).v);
    }
}
