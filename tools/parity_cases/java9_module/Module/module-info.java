import java.util.function.Supplier;

/** doc */
@Deprecated
open module m.one {
    requires java.logging;
    requires transitive java.xml;
    requires static java.sql;
    exports m.api;
    exports m.impl to java.logging, java.xml;
    uses Supplier;
    provides Runnable with m.impl.Impl;
}
