class LargeSwitchAndConstEdges {
    static int largeTable(int x) {
        switch (x) {
            case 0: return 0; case 1: return 3; case 2: return 6; case 3: return 9; case 4: return 12; case 5: return 15; case 6: return 18; case 7: return 21;
            case 8: return 24; case 9: return 27; case 10: return 30; case 11: return 33; case 12: return 36; case 13: return 39; case 14: return 42; case 15: return 45;
            case 16: return 48; case 17: return 51; case 18: return 54; case 19: return 57; case 21: return 63; case 22: return 66; case 23: return 69; case 24: return 72;
            case 25: return 75; case 26: return 78; case 27: return 81; case 28: return 84; case 29: return 87; case 30: return 90; case 31: return 93; case 32: return 96;
            case 33: return 99; case 34: return 102; case 35: return 105; case 36: return 108; case 37: return 111; case 38: return 114; case 39: return 117; case 41: return 123;
            case 42: return 126; case 43: return 129; case 44: return 132; case 45: return 135; case 46: return 138; case 47: return 141; case 48: return 144; case 49: return 147;
            case 50: return 150; case 51: return 153; case 52: return 156; case 53: return 159; case 54: return 162; case 55: return 165; case 56: return 168; case 57: return 171;
            case 58: return 174; case 59: return 177; case 61: return 183; case 62: return 186; case 63: return 189; case 64: return 192; case 65: return 195; case 66: return 198;
            case 67: return 201; case 68: return 204; case 69: return 207; case 70: return 210; case 71: return 213; case 72: return 216; case 73: return 219; case 74: return 222;
            case 75: return 225; case 76: return 228; case 77: return 231; case 78: return 234; case 79: return 237; case 81: return 243; case 82: return 246; case 83: return 249;
            case 84: return 252; case 85: return 255; case 86: return 258; case 87: return 261; case 88: return 264; case 89: return 267; case 90: return 270; case 91: return 273;
            case 92: return 276; case 93: return 279; case 94: return 282; case 95: return 285; case 96: return 288; case 97: return 291; case 98: return 294; case 99: return 297;
            case 101: return 303; case 102: return 306; case 103: return 309; case 104: return 312;
            default: return -1;
        }
    }

    static int largeLookup(int x) {
        switch (x) {
            case -1000000000: return 0; case -968584073: return 1; case -937168146: return 2; case -905752219: return 3;
            case -874336292: return 4; case -842920365: return 5; case -811504438: return 6; case -780088511: return 7;
            case -748672584: return 8; case -717256657: return 9; case -685840730: return 10; case -654424803: return 11;
            case -623008876: return 12; case -591592949: return 13; case -560177022: return 14; case -528761095: return 15;
            case -497345168: return 16; case -465929241: return 17; case -434513314: return 18; case -403097387: return 19;
            case -371681460: return 20; case -340265533: return 21; case -308849606: return 22; case -277433679: return 23;
            case -246017752: return 24; case -214601825: return 25; case -183185898: return 26; case -151769971: return 27;
            case -120354044: return 28; case -88938117: return 29; case -57522190: return 30; case -26106263: return 31;
            case 5309664: return 32; case 36725591: return 33; case 68141518: return 34; case 99557445: return 35;
            case 130973372: return 36; case 162389299: return 37; case 193805226: return 38; case 225221153: return 39;
            case 256637080: return 40; case 288053007: return 41; case 319468934: return 42; case 350884861: return 43;
            case 382300788: return 44; case 413716715: return 45; case 445132642: return 46; case 476548569: return 47;
            case 507964496: return 48; case 539380423: return 49; case 570796350: return 50; case 602212277: return 51;
            case 633628204: return 52; case 665044131: return 53; case 696460058: return 54; case 727875985: return 55;
            case 759291912: return 56; case 790707839: return 57; case 822123766: return 58; case 853539693: return 59;
            case 884955620: return 60; case 916371547: return 61; case -2147483648: return 62; case 2147483647: return 63;
            default: return -2;
        }
    }

    static String constEdges() {
        int i0 = -1, i1 = 0, i2 = 5, i3 = 6, i4 = 127, i5 = 128, i6 = -128, i7 = -129;
        int i8 = 32767, i9 = 32768, i10 = -32768, i11 = -32769;
        int imax = Integer.MAX_VALUE, imin = Integer.MIN_VALUE;
        long l0 = 0L, l1 = 1L, l2 = 2L, lmax = Long.MAX_VALUE, lmin = Long.MIN_VALUE;
        float f0 = 0.0f, fn = -0.0f, f1 = 1.0f, f2 = 2.0f, f3 = 3.0f;
        double d0 = 0.0, dn = -0.0, d1 = 1.0, d2 = 2.0;
        long isum = (long) i0 + i1 + i2 + i3 + i4 + i5 + i6 + i7 + i8 + i9 + i10 + i11 + imax + imin;
        long lxor = l0 ^ l1 ^ l2 ^ lmax ^ lmin;
        int fbits = Float.floatToRawIntBits(f0) ^ Float.floatToRawIntBits(fn) ^ Float.floatToRawIntBits(f1 + f2 + f3);
        long dbits = Double.doubleToRawLongBits(d0) ^ Double.doubleToRawLongBits(dn) ^ Double.doubleToRawLongBits(d1 + d2);
        return isum + ":" + lxor + ":" + fbits + ":" + dbits;
    }

    public static void main(String[] args) {
        int tsum = 0;
        for (int i = -1; i <= 105; i++) {
            tsum += largeTable(i);
        }
        int lsum = largeLookup(Integer.MIN_VALUE) + largeLookup(Integer.MAX_VALUE) + largeLookup(0) + largeLookup(-1000000000);
        System.out.println(tsum + " " + lsum + " " + constEdges());
    }
}
