import java.util.*;
class YieldLines {
  static class R implements AutoCloseable { public void close() { } } static void c(Object o) { } static int f() { return 1; } Object o;
  int a(int i) { return switch (i) { case 1: {
      try (R r = new R()) {
        if (i > 2)
          yield 5;
        c(r); }
      yield 6; } default: yield 7; }; }
  int b(int i) { return switch (i) { case 1: {
      try {
        if (i > 2)
          yield f();
        c(o);
      } finally {
        c(this); }
      yield f(); } default: yield 7; }; }
  int d(int i) { return f() + switch (i) { case 1: {
      try {
        if (i > 2)
          yield f();
        c(o);
      } finally {
        c(this); }
      yield 4; } default: yield 7; }; }
  int e(int i) { return switch (i) { case 1: {
      try {
        yield f();
      } catch (RuntimeException e) {
        c(o);
        yield 3;
      } finally {
        c(this);
        c(o); }
      } default: yield 7; }; }
  int g(int i) { return switch (i) { case 1: {
      synchronized (o) {
        if (i > 2)
          yield f();
        c(o);
      }
      yield 4; } default: yield 7; }; }
  boolean h(int i) { if (switch (i) { case 1: {
      try {
        if (i > 2)
          yield i > 5;
        c(o);
      } finally {
        c(this); }
      yield f() > 4; } default: yield true; }) return true; return false; }
}
