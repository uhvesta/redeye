enum Day {
    MON, TUE, WED, SAT, SUN
}

class Main {
    static String describeInt(int x) {
        switch (x) {
            case 1:
                return "one";
            case 2:
            case 3:
                return "two-or-three";
            default:
                return "other";
        }
    }

    static int scoreString(String s) {
        return switch (s) {
            case "alpha" -> 10;
            case "beta", "gamma" -> 20;
            default -> -1;
        };
    }

    static boolean isWeekend(Day d) {
        return switch (d) {
            case SAT, SUN -> true;
            case MON, TUE, WED -> false;
        };
    }

    public static void main(String[] args) {
        System.out.println(describeInt(1) + "," + describeInt(3) + "," + describeInt(9));
        System.out.println(scoreString("alpha") + "," + scoreString("gamma") + "," + scoreString("z"));
        System.out.println(isWeekend(Day.MON) + "," + isWeekend(Day.SUN));
    }
}
