class SwitchEmptyForms {
    static int calls = 0;

    static int bump() {
        calls++;
        return calls;
    }

    static void emptyInt(int x) {
        switch (x) {
        }
    }

    static void emptyByte(byte b) {
        switch (b) {
        }
    }

    static void emptyShort(short s) {
        switch (s) {
        }
    }

    static void emptyChar(char c) {
        switch (c) {
        }
    }

    static void emptyBoxed(Integer i) {
        switch (i) {
        }
    }

    static void emptyString(String s) {
        switch (s) {
        }
    }

    public static void main(String[] args) {
        switch (bump()) {
        }
        emptyInt(42);
        emptyByte((byte) -1);
        emptyShort((short) 1000);
        emptyChar('Z');
        emptyBoxed(Integer.valueOf(7));
        emptyString("ok");
        int npes = 0;
        try { emptyBoxed(null); } catch (NullPointerException e) { npes++; }
        try { emptyString(null); } catch (NullPointerException e) { npes++; }
        System.out.println(calls + " " + npes);
    }
}
