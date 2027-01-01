package test;

abstract class PkgPrivBase<T> {
    public String tag() { return "base"; }
    @Override
    public String toString() { return "PkgPrivBase"; }
}

interface IfaceHolder {
    PkgPrivBase<String> FIELD_ANON = new PkgPrivBase<String>() {};

    static <T> PkgPrivBase<T> methodAnon() {
        return new PkgPrivBase<T>() {};
    }

    static <T> PkgPrivBase<T> methodLocal() {
        class Local extends PkgPrivBase<T> {}
        return new Local();
    }

    class Member extends PkgPrivBase<String> {}
}

public class PkgPrivSuperBridge extends PkgPrivBase<String> {
    static class PkgMember extends PkgPrivBase<String> {}
    protected static class ProtMember extends PkgPrivBase<String> {}
    public static class PubMember extends PkgPrivBase<String> {}

    public static String check() {
        return IfaceHolder.FIELD_ANON.toString()
            + IfaceHolder.methodAnon().toString()
            + IfaceHolder.methodLocal().toString()
            + new IfaceHolder.Member().tag()
            + new PkgPrivSuperBridge().tag()
            + new PubMember().tag();
    }
}
