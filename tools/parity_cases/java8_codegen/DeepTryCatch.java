class DeepTryCatch {
    static String run(int mode) {
        StringBuilder sb = new StringBuilder();
        try {
            try {
                try {
                    try {
                        try {
                            try {
                                try {
                                    try {
                                        try {
                                            try {
                                                if (mode == 1) throw new IllegalArgumentException("ia");
                                                if (mode == 2) throw new IllegalStateException("is");
                                                if (mode == 3) throw new ArithmeticException("ar");
                                                if (mode == 4) throw new UnsupportedOperationException("uo");
                                                sb.append("ok");
                                            } catch (IllegalArgumentException e) {
                                                sb.append("c1:").append(e.getMessage());
                                            }
                                        } finally {
                                            sb.append(":f1");
                                        }
                                    } catch (IllegalStateException e) {
                                        sb.append("c2:").append(e.getMessage());
                                    }
                                } finally {
                                    sb.append(":f2");
                                }
                            } catch (ArithmeticException e) {
                                sb.append("c3:").append(e.getMessage());
                                throw e;
                            }
                        } catch (ArithmeticException e) {
                            sb.append(":c4");
                        }
                    } finally {
                        sb.append(":f3");
                    }
                } catch (UnsupportedOperationException e) {
                    sb.append("c5:").append(e.getMessage());
                }
            } finally {
                sb.append(":f4");
            }
        } catch (RuntimeException e) {
            sb.append(":outer");
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        for (int i = 0; i <= 4; i++) {
            System.out.println(run(i));
        }
    }
}
