String prefix = "compact";

String tag(int n) {
    return prefix + "-" + n;
}

void main() {
    IO.print("io:");
    IO.println(tag(1));
    IO.println();
    IO.println(42);
    IO.println((Object) null);
    java.lang.IO.println("qualified");
}
