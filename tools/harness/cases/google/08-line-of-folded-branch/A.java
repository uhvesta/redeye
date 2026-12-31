class A {
  String f(boolean b) {
    return "x".concat(
        b
            ? "one"
                + "two"
            : "three"
                + "four"
                + "five");
  }
}
