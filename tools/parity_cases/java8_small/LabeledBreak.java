class LabeledBreak {
    public static void main(String[] args) {
        int n = 0;
        out: for (int i = 0; i < 5; i++) for (int j = 0; j < 5; j++) { if (j == 2) continue out; if (i == 3) break out; n++; }
        System.out.println(n);
    }
}
