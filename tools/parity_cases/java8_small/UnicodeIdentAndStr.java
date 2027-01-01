class UnicodeIdentAndStr {
    static class 計算 {
        static int café = 7;
        static int λ演算(int π) {
            return π * 2 + café;
        }
    }

    public static void main(String[] args) {
        int α = 3;
        int β = 4;
        int 値 = 計算.λ演算(α + β);
        String s2 = "café";
        String s3 = "€中";
        String nul = "a\u0000b";
        String emo = "😀";
        String emoEsc = "\uD83D\uDE00";
        System.out.println(
            値 + " "
            + s2.length() + ":" + Integer.toHexString(s2.charAt(3)) + " "
            + s3.length() + ":" + Integer.toHexString(s3.charAt(0)) + ":" + Integer.toHexString(s3.charAt(1)) + " "
            + nul.length() + ":" + (int) nul.charAt(1) + " "
            + emo.length() + ":" + emo.equals(emoEsc) + ":" + Integer.toHexString(emo.codePointAt(0))
        );
    }
}
