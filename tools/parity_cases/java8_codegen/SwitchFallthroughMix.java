class SwitchFallthroughMix {
    static int cascade(int x) {
        int acc = 0;
        switch (x) {
            case 1:
                int shared = 10;
                acc += shared;
            case 2:
                shared = 20;
                acc += shared;
                if (x == 2) {
                    break;
                }
            case 3:
                acc += 30;
            case 4:
                acc += 40;
                break;
            case 5:
                acc += 50;
            default:
                acc += 1;
        }
        return acc;
    }

    static int inLoop(int limit) {
        int total = 0;
        outer:
        for (int i = 0; i < limit; i++) {
            switch (i % 5) {
                case 0:
                    total += 1;
                case 1:
                    total += 2;
                    continue;
                case 2:
                    total += 4;
                    break;
                case 3:
                    if (i > 7) {
                        break outer;
                    }
                    total += 8;
                default:
                    total += 16;
            }
            total += 100;
        }
        return total;
    }

    public static void main(String[] args) {
        for (int i = 0; i <= 6; i++) {
            System.out.print(cascade(i) + " ");
        }
        System.out.println(inLoop(15));
    }
}
