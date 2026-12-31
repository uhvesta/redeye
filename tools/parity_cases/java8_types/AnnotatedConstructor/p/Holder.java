package p;

import q.Part;

public class Holder {
    final Part part;

    @Deprecated
    public Holder(Part part) {
        this.part = part;
    }

    class In {
        @Deprecated
        In(Part part) {}
    }

    public static void main(String[] args) {
        System.out.println(new Holder(new Part(3)).part.n);
    }
}
