import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;

class Main {
    public static void main(String[] args) {
        ArrayList<String> list = new ArrayList<String>();
        list.add("banana");
        list.add("apple");
        list.add("cherry");
        Collections.sort(list);
        System.out.println("list=" + list.toString() + " size=" + list.size());
        String first = list.get(0);
        System.out.println("first=" + first);

        HashMap<String, Integer> map = new HashMap<String, Integer>();
        map.put("one", 1);
        map.put("two", 2);
        map.put("three", 3);
        System.out.println("map.size=" + map.size() + " two=" + map.get("two") + " hasOne=" + map.containsKey("one"));

        int[] nums = new int[] { 5, 2, 9, 1, 3 };
        Arrays.sort(nums);
        System.out.println("sorted=" + Arrays.toString(nums));
    }
}
