import static java.lang.Math.max;
import static java.lang.Math.abs;
import java.util.Objects;

class Animal {
    String sound() {
        return "...";
    }
}

class Dog extends Animal {
    String sound() {
        return "woof";
    }
}

class Cat extends Animal {
    String sound() {
        return "meow";
    }
}

class Main {
    static Animal pick(boolean wantDog) {
        return wantDog ? new Dog() : new Cat();
    }

    static String maybeName(boolean present) {
        String s = present ? ("ok:" + max(3, 9)) : null;
        return Objects.toString(s);
    }

    public static void main(String[] args) {
        System.out.println("p1=" + pick(true).sound());
        System.out.println("p2=" + pick(false).sound());
        System.out.println("m1=" + maybeName(true));
        System.out.println("m2=" + maybeName(false));
        System.out.println("math=" + max(10, 25) + "," + abs(-42));
    }
}
