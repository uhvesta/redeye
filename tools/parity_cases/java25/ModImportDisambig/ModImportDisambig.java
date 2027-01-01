import module java.base;
import module java.sql;
import java.util.Date;

class ModImportDisambig {
    public static void main(String[] args) {
        List<String> items = List.of("a", "b");
        System.out.println(Date.class.getName() + " " + items.size() + " " + Types.INTEGER);
    }
}
