class SwitchEnumExt {
    static int f(ExtEnum e) {
        switch (e) {
            case X: return 1;
            case Y: return 2;
            default: return 3;
        }
    }

    public static void main(String[] args) {
        System.out.println(f(ExtEnum.X) + "," + f(ExtEnum.Z));
    }
}
