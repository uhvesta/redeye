class T {
    void f(int i, String s) {
        switch (i) { case "a": break; }
        switch (s) { case "a": break; case "a": break; }
        switch (i) { case 1: case 1: }
    }
}
