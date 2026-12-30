module m.bad {
    requires no.such.module;
    exports not.there;
    provides Runnable with String;
}
