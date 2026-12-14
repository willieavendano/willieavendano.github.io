import java.util.ArrayList;
import java.util.List;

public class Rain {
    static double mean(ArrayList<Integer> rain) {
        double sum = 0.0;
        int count = 0;
        for (int mm : rain) {
            if (mm >= 0) {
                sum += mm;
                count++;
            }
        }
        if (count == 0) return -1.0;
        return sum / count;
    }

    static void check(String label, ArrayList<Integer> data,
                      double expected) {
        double actual = mean(data);
        String verdict = Math.abs(actual - expected) < 1e-9 ? "PASS" : "FAIL";
        System.out.printf("%-10s %6.2f    %s%n", label, actual, verdict);
    }

    public static void main(String[] args) {
        var week = new ArrayList<>(List.of(8, -1, -1, 0, 15));
        check("Daily mean", week, 23.0 / 3);
        check("Dry day", new ArrayList<>(List.of(0)), 0);
        check("Missing", new ArrayList<>(List.of(-1, -1)), -1);
        check("Empty", new ArrayList<>(), -1);
        System.out.println("Readings: " + week);
    }
}
