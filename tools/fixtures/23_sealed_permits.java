sealed interface Shape permits Circle, Rect {
    int area();
}

final class Circle implements Shape {
    final int r;

    Circle(int r) {
        this.r = r;
    }

    public int area() {
        return 3 * r * r;
    }
}

non-sealed class Rect implements Shape {
    final int w;
    final int h;

    Rect(int w, int h) {
        this.w = w;
        this.h = h;
    }

    public int area() {
        return w * h;
    }
}

class Square extends Rect {
    Square(int side) {
        super(side, side);
    }
}

class Main {
    static String describe(Shape s) {
        if (s instanceof Circle c) {
            return "circle:" + c.area();
        }
        if (s instanceof Rect r) {
            return "rect:" + r.area();
        }
        return "other";
    }

    public static void main(String[] args) {
        Shape c = new Circle(4);
        Shape r = new Rect(3, 5);
        Shape sq = new Square(6);
        System.out.println(describe(c));
        System.out.println(describe(r));
        System.out.println(describe(sq));
    }
}
