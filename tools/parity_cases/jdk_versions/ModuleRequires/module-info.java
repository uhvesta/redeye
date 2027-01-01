module demo.jdk.diff {
    requires java.base;
    requires transitive java.logging;
    requires static java.sql;
    exports pkg;
    opens pkg to java.base;
    uses java.lang.Runnable;
    provides java.lang.Runnable with pkg.Impl;
}
