public class InheritedOuterNew {
    static class Outer<T> {
        class Inner {
            final T value;
            Inner() { this.value = null; }
            Inner(T value) { this.value = value; }
            T get() { return value; }
        }
    }

    static class Sub extends Outer<String> {
        Inner make(String s) {
            return new Inner(s);
        }
    }

    public static void main(String[] args) {
        Sub sub = new Sub();
        Outer<String>.Inner a = new Sub().new Inner();
        Outer<String>.Inner b = new Sub().new Inner("two");
        Outer<String>.Inner c = sub.make("three");
        System.out.println(a.get() + "," + b.get() + "," + c.get());
    }
}
