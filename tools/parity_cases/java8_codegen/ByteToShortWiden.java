class ByteToShortWiden {
    static short widen(byte b) {
        return b;
    }

    static short widenAssign(byte b) {
        short s = b;
        return s;
    }

    public static void main(String[] args) {
        byte[] vals = {Byte.MIN_VALUE, -1, 0, 1, 42, Byte.MAX_VALUE};
        for (byte v : vals) {
            System.out.println(widen(v) + "," + widenAssign(v));
        }
    }
}
