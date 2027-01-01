class SwitchDenseTable {
    static int contiguous(int x) {
        switch (x) {
            case -10: return 0;  case -9: return 1;  case -8: return 2;  case -7: return 3;
            case -6: return 4;   case -5: return 5;  case -4: return 6;  case -3: return 7;
            case -2: return 8;   case -1: return 9;  case 0: return 10;  case 1: return 11;
            case 2: return 12;   case 3: return 13;  case 4: return 14;  case 5: return 15;
            case 6: return 16;   case 7: return 17;  case 8: return 18;  case 9: return 19;
            case 10: return 20;  case 11: return 21; case 12: return 22; case 13: return 23;
            case 14: return 24;  case 15: return 25; case 16: return 26; case 17: return 27;
            case 18: return 28;  case 19: return 29; case 20: return 30; case 21: return 31;
            case 22: return 32;  case 23: return 33; case 24: return 34; case 25: return 35;
            default: return -99;
        }
    }

    static int gapped(int x) {
        switch (x) {
            case 100: return 1;
            case 102: return 2;
            case 104: return 3;
            case 106: return 4;
            case 108: return 5;
            case 110: return 6;
            case 112: return 7;
            case 114: return 8;
            case 116: return 9;
            case 118: return 10;
            default: return 0;
        }
    }

    public static void main(String[] args) {
        int sum = 0;
        for (int i = -12; i <= 27; i++) {
            sum += contiguous(i);
        }
        int gsum = 0;
        for (int i = 99; i <= 119; i++) {
            gsum += gapped(i) * (i - 98);
        }
        System.out.println(sum + " " + gsum + " " + gapped(101) + " " + gapped(110));
    }
}
