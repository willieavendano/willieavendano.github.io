import java.util.ArrayList;
import java.util.Arrays;

/** Independent practice. Predict each output before running this file. */
public class SalesAudit {
    // One deliberate logic bug. Count entries strictly greater than target.
    public static int countAbove(ArrayList<Integer> sales, int target) {
        int count = 0;
        for (int i = 0; i < sales.size() - 1; i++) {
            if (sales.get(i) > target) {
                count++;
            }
        }
        return count;
    }

    // Problem 5. Each row can have a different number of entries.
    public static int countGrid(int[][] week, int target) {
        // TODO Visit each cell once. Run the grid tests after implementing.
        throw new UnsupportedOperationException("Complete problem 5 first");
    }

    private static void test(int target, int expected, Integer... values) {
        ArrayList<Integer> sales = new ArrayList<>(Arrays.asList(values));
        int actual = countAbove(sales, target);
        System.out.printf("%s above %d   expected %d   got %d   %s%n",
                sales, target, expected, actual, actual == expected ? "PASS" : "CHECK");
    }

    public static void main(String[] args) {
        test(10, 2, 8, 12, 10, 9, 14);
        test(10, 0);
        test(10, 0, 10);
        test(10, 1, 11);
        test(10, 1, 11, 10);
        test(15, 1, 17, 12, 15);
        // Add your own tests here.
        if (args.length > 0 && args[0].equals("grid")) {
            int[][] week = {{7, 12}, {}, {13, 10, 15}};
            System.out.println("Grid   expected 3   got " + countGrid(week, 10));
            System.out.println("Empty grid   expected 0   got " + countGrid(new int[0][], 10));
        }
    }
}
