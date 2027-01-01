class LabeledBreakInFinally {
    static class MyEx extends Exception {}

    static String preserve() throws MyEx {
        String log = "";
        try {
            log += "try:";
            throw new MyEx();
        } finally {
            L: {
                log += "fin";
                if (log.length() > 0) {
                    break L;
                }
                log += "never";
            }
            if (log.equals("try:fin")) {
                log = "";
            }
        }
    }

    static String swallow() {
        String res = "none";
        outer: {
            try {
                throw new MyEx();
            } finally {
                res = "swallowed";
                break outer;
            }
        }
        return res;
    }

    public static void main(String[] args) {
        String out;
        try {
            out = preserve();
        } catch (MyEx e) {
            out = "caught";
        }
        System.out.println(out + " " + swallow());
    }
}
