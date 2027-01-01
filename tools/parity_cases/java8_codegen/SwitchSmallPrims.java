class SwitchSmallPrims {
    static int onByte(byte b) {
        switch (b) {
            case -128: return 1;
            case -1: return 2;
            case 0: return 3;
            case 1: return 4;
            case 'A': return 5;
            case 127: return 6;
            default: return 0;
        }
    }

    static int onShort(short s) {
        switch (s) {
            case Short.MIN_VALUE: return 10;
            case -129: return 20;
            case -1: return 30;
            case 0: return 40;
            case 1: return 50;
            case 128: return 60;
            case Short.MAX_VALUE: return 70;
            default: return -1;
        }
    }

    static int onChar(char c) {
        switch (c) {
            case 0: return 100;
            case '\t': return 200;
            case '0': return 300;
            case 127: return 400;
            case '\u00ff': return 500;
            case '\u7fff': return 600;
            case '\uffff': return 700;
            default: return -2;
        }
    }

    static int onBoxedByte(Byte b) {
        switch (b) {
            case -128: return 1;
            case 127: return 2;
            default: return 3;
        }
    }

    static int onBoxedShort(Short s) {
        switch (s) {
            case -32768: return 4;
            case 32767: return 5;
            default: return 6;
        }
    }

    static int onBoxedChar(Character c) {
        switch (c) {
            case 0: return 7;
            case 65535: return 8;
            default: return 9;
        }
    }

    public static void main(String[] args) {
        for (byte b : new byte[] { -128, -1, 0, 1, 65, 127, 5 }) {
            System.out.print(onByte(b) + " ");
        }
        for (short s : new short[] { Short.MIN_VALUE, -129, -1, 0, 1, 128, Short.MAX_VALUE, 99 }) {
            System.out.print(onShort(s) + " ");
        }
        for (char c : new char[] { 0, '\t', '0', 127, '\u00ff', '\u7fff', '\uffff', 'x' }) {
            System.out.print(onChar(c) + " ");
        }
        int npes = 0;
        try { onBoxedByte(null); } catch (NullPointerException e) { npes++; }
        try { onBoxedShort(null); } catch (NullPointerException e) { npes++; }
        try { onBoxedChar(null); } catch (NullPointerException e) { npes++; }
        System.out.println(onBoxedByte((byte) -128) + onBoxedShort((short) 32767) + onBoxedChar('\uffff') + " " + npes);
    }
}
