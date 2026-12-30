import module java.base;
import module java.logging;

class ModuleImport { public static void main(String[] args) { List<String> l = new ArrayList<>(List.of("b", "a")); Collections.sort(l); System.out.println(l + " " + Level.INFO + Stream.of(1).toList()); } }
