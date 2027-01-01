class SignedZeroBits {
    static final float PF = 0.0f;
    static final float NF = -0.0f;
    static final double PD = 0.0;
    static final double ND = -0.0;

    static float negF(float x) {
        return -x;
    }

    static double negD(double x) {
        return -x;
    }

    public static void main(String[] args) {
        float lpf = 0.0f;
        float lnf = -0.0f;
        double lpd = 0.0;
        double lnd = -0.0;

        System.out.println(Float.floatToRawIntBits(PF) + " " + Float.floatToRawIntBits(NF));
        System.out.println(Float.floatToRawIntBits(lpf) + " " + Float.floatToRawIntBits(lnf) + " " + Float.floatToRawIntBits(negF(0.0f)));
        System.out.println(Double.doubleToRawLongBits(PD) + " " + Double.doubleToRawLongBits(ND));
        System.out.println(Double.doubleToRawLongBits(lpd) + " " + Double.doubleToRawLongBits(lnd) + " " + Double.doubleToRawLongBits(negD(0.0)));
        System.out.println((PF == NF) + " " + (PD == ND) + " " + (1.0f / PF) + " " + (1.0f / NF) + " " + (1.0 / PD) + " " + (1.0 / ND));
        System.out.println(Float.valueOf(PF).equals(Float.valueOf(NF)) + " " + Double.valueOf(PD).equals(Double.valueOf(ND)));
    }
}
