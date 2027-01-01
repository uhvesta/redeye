class BoundarySwitch {
    static int tableEdge4(int x) {
        switch (x) {
            case 0: return 10;
            case 1: return 11;
            case 2: return 12;
            case 9: return 19;
            default: return -1;
        }
    }

    static int lookupEdge4(int x) {
        switch (x) {
            case 0: return 20;
            case 1: return 21;
            case 2: return 22;
            case 10: return 30;
            default: return -2;
        }
    }

    static int tableEdge5(int x) {
        switch (x) {
            case 0: return 1;
            case 1: return 2;
            case 2: return 3;
            case 3: return 4;
            case 14: return 5;
            default: return 0;
        }
    }

    static int lookupEdge5(int x) {
        switch (x) {
            case 0: return 1;
            case 1: return 2;
            case 2: return 3;
            case 3: return 4;
            case 15: return 5;
            default: return 0;
        }
    }

    static int extreme(int x) {
        switch (x) {
            case Integer.MIN_VALUE: return 1;
            case Integer.MIN_VALUE + 1: return 2;
            case -1: return 3;
            case 0: return 4;
            case 1: return 5;
            case Integer.MAX_VALUE - 1: return 6;
            case Integer.MAX_VALUE: return 7;
            default: return 8;
        }
    }

    static int empty(int x) {
        switch (x) {}
        return x + 1;
    }

    static int single(int x) {
        switch (x) {
            case 42: return 1;
        }
        return 0;
    }

    static int onlyDefault(int x) {
        switch (x) {
            default: return 9;
        }
    }

    public static void main(String[] args) {
        System.out.println(tableEdge4(0) + " " + tableEdge4(9) + " " + tableEdge4(5));
        System.out.println(lookupEdge4(0) + " " + lookupEdge4(10) + " " + lookupEdge4(5));
        System.out.println(tableEdge5(3) + " " + tableEdge5(14) + " " + lookupEdge5(15) + " " + lookupEdge5(9));
        System.out.println(extreme(Integer.MIN_VALUE) + " " + extreme(Integer.MIN_VALUE + 1) + " " + extreme(-1)
            + " " + extreme(0) + " " + extreme(1) + " " + extreme(Integer.MAX_VALUE - 1)
            + " " + extreme(Integer.MAX_VALUE) + " " + extreme(7));
        System.out.println(empty(3) + " " + single(42) + " " + single(1) + " " + onlyDefault(99));
    }
}
