class Main {
    public static void main(String[] args) {
        StringBuilder sb = new StringBuilder();
        outer:
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4; j++) {
                if (j == 1 && i == 1) {
                    continue outer;
                }
                if (i == 2 && j == 2) {
                    break outer;
                }
                sb.append(i).append(j).append(",");
            }
        }
        System.out.println("grid=" + sb.toString());

        int count = 0;
        blk: {
            count += 10;
            if (count == 10) {
                break blk;
            }
            count += 99;
        }
        System.out.println("blk=" + count);
    }
}
