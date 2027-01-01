class CondMixedPolyArms {
    static String kind(Object o) {
        return o == null ? "null" : o.getClass().getSimpleName();
    }

    static Object mixedIntBool(boolean c) {
        return c ? 1 : true;
    }

    static Object nullOrInt(boolean c) {
        return c ? null : 1;
    }

    static Object nullOrBool(boolean c) {
        return c ? null : true;
    }

    static Object nestedSwitch(boolean c, int k) {
        return c ? switch (k) {
            case 1 -> 1;
            default -> 2;
        } : 3;
    }

    public static void main(String[] args) {
        Object a1 = true ? 1 : true;
        Object a2 = mixedIntBool(false);
        Object b1 = nullOrInt(true);
        Object b2 = nullOrInt(false);
        Object d1 = nullOrBool(true);
        Object d2 = nullOrBool(false);
        Object e1 = nestedSwitch(true, 1);
        Object e2 = nestedSwitch(true, 9);
        Object e3 = nestedSwitch(false, 1);
        System.out.println(kind(a1) + ":" + a1 + " " + kind(a2) + ":" + a2);
        System.out.println(kind(b1) + ":" + b1 + " " + kind(b2) + ":" + b2);
        System.out.println(kind(d1) + ":" + d1 + " " + kind(d2) + ":" + d2);
        System.out.println(kind(e1) + ":" + e1 + " " + kind(e2) + ":" + e2 + " " + kind(e3) + ":" + e3);
    }
}
