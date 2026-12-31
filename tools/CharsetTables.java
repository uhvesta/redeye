import java.nio.*;
import java.nio.charset.*;
import java.util.*;

/**
 * Prints cli/charset_tables.blood: the charsets of the JDK that have one byte per character and ASCII in the lower half, as
 * java.nio.charset.Charset answers for them. `java CharsetTables.java NAMES...` keeps only charsets and aliases in the files
 * NAMES, each written by `java CharsetTables.java --names` with another JDK, so that the table holds for all of them.
 */
public class CharsetTables {
    static String half(Charset c) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 256; i++) {
            CharBuffer out = CharBuffer.allocate(4);
            CoderResult r = c.newDecoder().onMalformedInput(CodingErrorAction.REPORT).onUnmappableCharacter(CodingErrorAction.REPORT)
                .decode(ByteBuffer.wrap(new byte[] {(byte) i}), out, true);
            int cp = r.isError() || out.position() == 0 ? 0xFFFD : out.get(0);
            if (out.position() > 1) return null;
            if (i < 128) { if (cp != i) return null; } else sb.append(String.format("%04x", cp));
        }
        return sb.toString();
    }

    public static void main(String[] args) throws Exception {
        TreeMap<String, String> tables = new TreeMap<>();
        TreeMap<String, TreeSet<String>> names = new TreeMap<>();
        for (Charset c : Charset.availableCharsets().values()) {
            if (c.name().startsWith("UTF") || c.name().startsWith("x-UTF") || c.name().startsWith("ISO-2022") || c.name().contains("JIS") || c.name().equals("CESU-8")) continue;
            if (c.newDecoder().maxCharsPerByte() != 1.0f || c.newDecoder().averageCharsPerByte() != 1.0f) continue;
            String t = half(c);
            if (t == null) continue;
            // A charset with characters of more bytes leaves lead bytes without a meaning of their own.
            if (c.canEncode() && c.newEncoder().maxBytesPerChar() > 1.0f) continue;
            TreeSet<String> all = new TreeSet<>();
            all.add(c.name().toLowerCase(Locale.ROOT));
            for (String a : c.aliases()) all.add(a.toLowerCase(Locale.ROOT));
            tables.put(c.name(), t);
            names.put(c.name(), all);
        }
        if (args.length == 1 && args[0].equals("--names")) {
            for (String n : tables.keySet()) System.out.println(n + " " + tables.get(n) + " " + String.join(" ", names.get(n)));
            return;
        }
        for (String f : args) {
            Set<String> seen = new HashSet<>();
            for (String line : java.nio.file.Files.readAllLines(java.nio.file.Path.of(f))) {
                String[] w = line.split(" ");
                if (!w[1].equals(tables.get(w[0]))) continue;
                seen.add(w[0]);
                names.get(w[0]).retainAll(Arrays.asList(w).subList(2, w.length));
            }
            tables.keySet().retainAll(seen);
        }
        System.out.println("/// Written by tools/CharsetTables.java.");
        System.out.println("namespace redeye\n");
        System.out.println("/// The upper half of each charset of one byte, four hexadecimal digits a character, and the names that Java knows it by.");
        System.out.println("pub fn byte_charsets() -> Vec<(str, str)> {\n    [");
        for (String n : tables.keySet()) System.out.println("        (\"" + String.join(" ", names.get(n)) + "\", \"" + tables.get(n) + "\"),");
        System.out.println("    ]\n}");
    }
}
