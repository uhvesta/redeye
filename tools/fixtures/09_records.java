record Point(int x, int y) {
    Point {
        if (x < 0 || y < 0) {
            throw new IllegalArgumentException("negative");
        }
    }

    int manhattan() {
        return x + y;
    }
}

class Main {
    public static void main(String[] args) {
        Point p1 = new Point(3, 4);
        Point p2 = new Point(3, 4);
        Point p3 = new Point(1, 2);
        System.out.println(p1.x() + "," + p1.y() + "," + p1.manhattan());
        System.out.println(p1.toString());
        System.out.println("eq:" + p1.equals(p2) + "," + p1.equals(p3));
        System.out.println("hc:" + (p1.hashCode() == p2.hashCode()));
    }
}
