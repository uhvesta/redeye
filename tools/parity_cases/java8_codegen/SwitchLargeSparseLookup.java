class SwitchLargeSparseLookup {
    static int sparse(int x) {
        switch (x) {
            case Integer.MAX_VALUE: return 32;
            case -1000000000: return 2;
            case 500000: return 20;
            case -500000: return 10;
            case 0: return 15;
            case Integer.MIN_VALUE: return 1;
            case 900000000: return 30;
            case -900000000: return 3;
            case 1000000: return 21;
            case -1000000: return 9;
            case 750000000: return 29;
            case -750000000: return 4;
            case 2500000: return 22;
            case -2500000: return 8;
            case 500000000: return 28;
            case -500000000: return 5;
            case 10000000: return 23;
            case -10000000: return 7;
            case 250000000: return 27;
            case -250000000: return 6;
            case 50000000: return 24;
            case 100000000: return 25;
            case 150000000: return 26;
            case 1000000000: return 31;
            case 12345: return 16;
            case -12345: return 14;
            case 67890: return 17;
            case -67890: return 13;
            case 111111: return 18;
            case -111111: return 12;
            case 222222: return 19;
            case -222222: return 11;
            default: return -1;
        }
    }

    public static void main(String[] args) {
        int[] probes = {
            Integer.MIN_VALUE, Integer.MIN_VALUE + 1, -1000000000, -500000000,
            -1000000, -12345, -1, 0, 1, 12345, 500000, 100000000,
            900000000, 1000000000, Integer.MAX_VALUE - 1, Integer.MAX_VALUE
        };
        for (int p : probes) {
            System.out.print(sparse(p) + " ");
        }
        System.out.println();
    }
}
