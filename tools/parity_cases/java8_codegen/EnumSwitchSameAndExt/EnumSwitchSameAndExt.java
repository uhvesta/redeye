class EnumSwitchSameAndExt {
    enum LocalDir { NORTH, EAST, SOUTH, WEST }

    static int sameTop(LocalDir d) {
        switch (d) {
            case NORTH: return 10;
            case SOUTH: return 20;
            case EAST:
            case WEST: return 30;
            default: return -1;
        }
    }

    static int external(ExtColor c) {
        if (false) {
            switch (c) {
                case VIOLET: return 99;
                default: break;
            }
        }
        switch (c) {
            case BLUE: return 3;
            case RED: return 1;
            default: return 0;
        }
    }

    static int externalSecond(ExtColor c) {
        switch (c) {
            case GREEN: return 20;
            case RED: return 10;
            default: return -10;
        }
    }

    static void emptyEnum(ExtColor c) {
        switch (c) {
        }
    }

    public static void main(String[] args) {
        for (LocalDir d : LocalDir.values()) {
            System.out.print(sameTop(d) + " ");
        }
        for (ExtColor c : ExtColor.values()) {
            System.out.print(external(c) + ":" + externalSecond(c) + " ");
        }
        emptyEnum(ExtColor.RED);
        try {
            sameTop(null);
            System.out.print("no-npe1 ");
        } catch (NullPointerException e) {
            System.out.print("npe1 ");
        }
        try {
            external(null);
            System.out.print("no-npe2 ");
        } catch (NullPointerException e) {
            System.out.print("npe2 ");
        }
        try {
            emptyEnum(null);
            System.out.print("no-npe3");
        } catch (NullPointerException e) {
            System.out.print("npe3");
        }
        System.out.println();
    }
}
