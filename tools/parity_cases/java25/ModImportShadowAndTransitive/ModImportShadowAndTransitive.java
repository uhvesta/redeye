import module java.base;
import module java.sql;
import java.util.*;

class ModImportShadowAndTransitive {
    public static void main(String[] args) {
        Class<?> dateType = Date.class;
        Class<?> sourceType = Source.class;
        List<String> items = List.of(dateType.getName(), sourceType.getName());
        System.out.println(items + " " + Types.INTEGER);
    }
}
