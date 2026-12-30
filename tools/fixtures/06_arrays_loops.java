class Main {
    public static void main(String[] args) {
        int[] nums = new int[] { 3, 1, 4, 1, 5, 9 };
        int sum = 0;
        for (int x : nums) {
            sum += x;
        }
        System.out.println("len:" + nums.length + ",sum:" + sum);

        String[] words = new String[3];
        words[0] = "alpha";
        words[1] = "beta";
        words[2] = "gamma";
        StringBuilder sb = new StringBuilder();
        for (String w : words) {
            if (sb.length() > 0) sb.append(",");
            sb.append(w);
        }
        System.out.println("words:" + sb.toString());

        int[][] grid = new int[][] { { 1, 2 }, { 3, 4 } };
        System.out.println("grid:" + grid[0][1] + "," + grid[1][0]);
    }
}
