package q;

import p.Base;

public class Derived extends Base {
    class Inner {
        void bump() {
            count++;
            Derived.super.count += 2;
            Derived.super.count--;
            text += "y";
            Derived.super.text += "z";
        }
    }

    public static void main(String[] args) {
        Derived d = new Derived();
        d.new Inner().bump();
        System.out.println(d.count + ":" + d.text);
    }
}
