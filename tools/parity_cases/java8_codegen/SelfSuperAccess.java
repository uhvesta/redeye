import java.util.function.IntSupplier;

class SelfSuperBase {
    int field = 7;

    int value(int x) {
        return x + 1;
    }

    int helper() {
        return 5;
    }
}

public class SelfSuperAccess extends SelfSuperBase {
    @Override
    int value(int x) {
        return x + 2;
    }

    int directCall() {
        return SelfSuperAccess.super.value(3);
    }

    int directField() {
        return SelfSuperAccess.super.field;
    }

    IntSupplier inLambda() {
        return () -> SelfSuperAccess.super.value(4);
    }

    IntSupplier asMref() {
        return SelfSuperAccess.super::helper;
    }
}
