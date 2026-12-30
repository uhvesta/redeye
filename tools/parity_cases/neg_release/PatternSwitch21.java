class T { int f(Object o) { return switch (o) { case String s -> 1; default -> 0; }; } }
