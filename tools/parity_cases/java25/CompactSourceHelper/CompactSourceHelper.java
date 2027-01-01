int count = 2;

int next() {
    count += 3;
    return count;
}

String format(String tag) {
    return tag + ":" + next() + ":" + count;
}

void main() {
    System.out.println(format("first"));
    System.out.println(format("second"));
}
