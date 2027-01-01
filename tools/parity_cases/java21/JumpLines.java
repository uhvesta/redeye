import java.util.*;
class JumpLines { AutoCloseable r() { return null; } boolean q(Object s) { return s == null; } static void c(Object o) { } static class R implements AutoCloseable { public void close() { } }
sealed interface N permits P, K {} record P(int a) implements N {} record K(int b) implements N {} 
int t1(List<N> l, N n, int i) throws Exception { // block break
  for (N s : l) {
    switch (s) {
  case P p: {
    break;
  }
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t2(List<N> l, N n, int i) throws Exception { // block continue
  for (N s : l) {
    switch (s) {
  case P p: {
    continue;
  }
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t3(List<N> l, N n, int i) throws Exception { // guard break
  for (N s : l) {
    switch (s) {
  case P p when i > 0:
    break;
  case P p2:
    c(p2);
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t4(List<N> l, N n, int i) throws Exception { // guard2
  for (N s : l) {
    switch (s) {
  case P p when i > 0:
    c(p);
    break;
  case P p2:
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t5(List<N> l, N n, int i) throws Exception { // empty then break
  for (N s : l) {
    switch (s) {
  case P p:
    ;
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t6(List<N> l, N n, int i) throws Exception { // if break
  for (N s : l) {
    switch (s) {
  case P p:
    if (i > 0)
      break;
    c(p);
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t7(List<N> l, N n, int i) throws Exception { // if cont
  for (N s : l) {
    switch (s) {
  case P p:
    if (i > 0)
      continue;
    c(p);
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t8(List<N> l, N n, int i) throws Exception { // arrow
  for (N s : l) {
    switch (s) {
  case P p -> {
    break;
  }
  
      case K z -> {
        c(z);
      }
    }
  }
  return 0;
}
int t9(List<N> l, N n, int i) throws Exception { // arrow continue
  for (N s : l) {
    switch (s) {
  case P p -> {
    continue;
  }
  
      case K z -> {
        c(z);
      }
    }
  }
  return 0;
}
int t10(List<N> l, N n, int i) throws Exception { // record pat
  for (N s : l) {
    switch (s) {
  case P(int a):
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t11(List<N> l, N n, int i) throws Exception { // record pat cont
  for (N s : l) {
    switch (s) {
  case P(int a):
    continue;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t12(List<N> l, N n, int i) throws Exception { // record pat _none
  for (N s : l) {
    switch (s) {
  case P(var a) when a > 1:
    continue;
  case P w:
    c(w);
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t13(List<N> l, N n, int i) throws Exception { // return v
  for (N s : l) {
    switch (s) {
  case P p:
    return 1;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t14(List<N> l, N n, int i) throws Exception { // decl then break
  for (N s : l) {
    switch (s) {
  case P p:
    int y;
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t15(List<N> l, N n, int i) throws Exception { // after unrelated instanceof
  for (N s : l) {
    if (s instanceof P p)
      continue;
    c(s);
  }
  return 0;
}
int t16(List<N> l, N n, int i) throws Exception { // instanceof 2
  for (N s : l) {
    if (s instanceof P p && i > 0) {
      break;
    }
    c(s);
  }
  return 0;
}
int t17(List<N> l, N n, int i) throws Exception { // enhanced for body only
  for (N s : l)
    break;
  return 0;
}
int t18(List<N> l, N n, int i) throws Exception { // enhanced for cont
  for (N s : l) {
    continue;
  }
  return 0;
}
int t19(List<N> l, N n, int i) throws Exception { // catch break
  for (N s : l) {
    try {
      c(s);
    } catch (RuntimeException e) {
      break;
    }
  }
  return 0;
}
int t20(List<N> l, N n, int i) throws Exception { // catch continue
  for (N s : l) {
    try {
      c(s);
    } catch (RuntimeException e) {
      continue;
    }
    c(l);
  }
  return 0;
}
int t21(List<N> l, N n, int i) throws Exception { // throw
  for (N s : l) {
    switch (s) {
  case P p:
    throw new Error();
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t22(List<N> l, N n, int i) throws Exception { // default
  for (N s : l) {
    switch (s) {
      case P p:
        c(p);
        break;
      default:
        break;
    }
  }
  return 0;
}
int t23(List<N> l, N n, int i) throws Exception { // string
  for (;i<9;) {
    switch (n.toString()) {
      case "a":
        break;
      default:
        return 1;
    }
  }
  return 0;
}
int t24(List<N> l, N n, int i) throws Exception { // default cont
  for (N s : l) {
    switch (s) {
      case P p:
        c(p);
        break;
      default:
        continue;
    }
  }
  return 0;
}
int t25(List<N> l, N n, int i) throws Exception { // nest r() new R()
  for (N s : l) {
  try (AutoCloseable zr = r()) {
    try (AutoCloseable zn = new R()) {
    if (i > 0)
      continue;
    c(s);
  }
  }
  }
  return 0;
}
int t26(List<N> l, N n, int i) throws Exception { // nest new R() r()
  for (N s : l) {
  try (AutoCloseable zn = new R()) {
    try (AutoCloseable zr = r()) {
    if (i > 0)
      continue;
    c(s);
  }
  }
  }
  return 0;
}
int t27(List<N> l, N n, int i) throws Exception { // fin(r)
  for (N s : l) {
  try {
  try (AutoCloseable zr = r()) {
    if (i > 0)
      continue;
    c(s);
  }
  } finally {
    c(l);
  }
  }
  return 0;
}
int t28(List<N> l, N n, int i) throws Exception { // r(fin)
  for (N s : l) {
  try (AutoCloseable zr = r()) {
    try {
  if (i > 0)
      continue;
    c(s);
  } finally {
    c(l);
  }
  }
  }
  return 0;
}
int t29(List<N> l, N n, int i) throws Exception { // two res
  for (N s : l) {
  try (AutoCloseable a = r(); R b = new R()) {
  if (i > 0)
      continue;
    c(s);
  }
  }
  return 0;
}
int t30(List<N> l, N n, int i) throws Exception { // two res2
  for (N s : l) {
  try (R b = new R(); AutoCloseable a = r()) {
  if (i > 0)
      continue;
    c(s);
  }
  }
  return 0;
}
int t31(List<N> l, N n, int i) throws Exception { // return v r
  for (N s : l) {
  try (AutoCloseable zr = r()) {
    if (i > 0)
      return 5;
    c(s);
  }
  }
  return 0;
}
int t32(List<N> l, N n, int i) throws Exception { // return call r
  for (N s : l) {
  try (AutoCloseable zr = r()) {
    if (i > 0)
      return s.hashCode();
    c(s);
  }
  }
  return 0;
}
int t33(List<N> l, N n, int i) throws Exception { // label
  x:
  for (N s : l) {
  for (;i<9;) {
  try (AutoCloseable zr = r()) {
    if (i > 0)
      continue x;
    c(s);
  }
  }
  }
  return 0;
}
int t34(List<N> l, N n, int i) throws Exception { // yield r
  i = switch (i) { case 1: {
  try (AutoCloseable zr = r()) {
    if (n == null)
      yield 5;
    c(n);
  }
    yield 7;
  } default: yield 9; };
  return 0;
}
int t35(List<N> l, N n, int i) throws Exception { // sync
  for (N s : l) {
  synchronized (s) {
  if (i > 0)
      continue;
  c(s);
  }
  }
  return 0;
}
int t36(List<N> l, N n, int i) throws Exception { // switch in try
  for (N s : l) {
  try (AutoCloseable zr = r()) {
    switch (i) {
  case 1:
    continue;
  case 2:
    c(s);
    break;
  }
  }
  }
  return 0;
}
int t37(List<N> l, N n, int i) throws Exception { // res var
  AutoCloseable w = r();
  for (N s : l) {
  try (w) {
  if (i > 0)
      continue;
  c(s);
  }
  }
  return 0;
}
int t38(List<N> l, N n, int i) throws Exception { // pat in r
  for (N s : l) {
  try (AutoCloseable zr = r()) {
    switch (s) {
  case P p:
    continue;
  case K z:
    c(s);
    break;
  }
  }
  }
  return 0;
}
int t39(List<N> l, N n, int i) throws Exception { // pat in new R
  for (N s : l) {
  try (AutoCloseable zn = new R()) {
    switch (s) {
  case P p:
    continue;
  case K z:
    c(s);
    break;
  }
  }
  }
  return 0;
}
int t40(List<N> l, N n, int i) throws Exception { // pat in finally
  for (N s : l) {
  try {
  switch (s) {
  case P p:
    continue;
  case K z:
    c(s);
    break;
  }
  } finally {
  c(l);
  }
  }
  return 0;
}
int t41(List<N> l, N n, int i) throws Exception { // local class
  for (N s : l) {
    switch (s) {
  case P p:
    class Q { }
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t42(List<N> l, N n, int i) throws Exception { // final const
  for (N s : l) {
    switch (s) {
  case P p:
    final int y = 1;
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t43(List<N> l, N n, int i) throws Exception { // inner loop
  for (N s : l) {
    switch (s) {
  case P p:
    while (true) {
      break;
    }
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
int t44(List<N> l, N n, int i) throws Exception { // yield pat
  i = switch (n) { case P p: {
    yield 5;
  } case K z: yield 9; };
  return 0;
}
int t45(List<N> l, N n, int i) throws Exception { // yield finally
  i = switch (i) { case 1: {
  try {
  if (n == null)
      yield 5;
    c(n);
  } finally {
  c(l);
  }
    yield 7;
  } default: yield 9; };
  return 0;
}
int t46(List<N> l, N n, int i) throws Exception { // labelled
  for (N s : l) {
    switch (s) {
  case P p:
    x: {
      break x;
    }
    c(p);
    break;
  
      case K z:
        c(z);
        break;
    }
  }
  return 0;
}
}
