int n = 3;
String greet(String s) { return "hi " + s + n; }
record R(int a) { }
void main() {
    n++;
    System.out.println(greet("x") + new R(n));
}
