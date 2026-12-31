class MeetTypes {
  interface I { } enum E1 implements I { A } enum E2 implements I { B } record R(int a) implements I { } static void o(Object x) { }
  I f1(int k, E1 a, E2 b, R c) { return switch (k) { case 1 -> a; case 2 -> b; default -> c; }; }
  I f2(int k, E1 a, E2 b, R c) { return switch (k) { case 1 -> c; case 2 -> a; default -> b; }; }
  I f3(int k, E1 a, E2 b, R c) { return switch (k) { case 1 -> a; case 2 -> c; default -> b; }; }
  I f4(int k, E1 a, E2 b, R c) { return switch (k) { case 1 -> a; case 2 -> b; case 3 -> null; case 4 -> b; default -> a; }; }
  I f5(int k, E1 a, E2 b, R c) { return switch (k) { case 1 -> a; case 2 -> b; case 3 -> c; case 4 -> b; default -> a; }; }
  I c1(boolean p, boolean q, E1 a, E2 b, R c) { return p ? a : q ? b : c; }
  I c2(boolean p, boolean q, E1 a, E2 b, R c) { return p ? c : q ? a : b; }
  I c3(boolean p, boolean q, E1 a, E2 b, R c) { return p ? (q ? a : b) : c; }
  I c4(boolean p, boolean q, E1 a, E2 b, R c) { return p ? (q ? a : c) : b; }
  I m1(int k, boolean q, E1 a, E2 b, R c) { return switch (k) { case 1 -> q ? a : b; default -> c; }; }
  I m2(int k, boolean q, E1 a, E2 b, R c) { return switch (k) { case 1 -> c; default -> q ? a : b; }; }
}
