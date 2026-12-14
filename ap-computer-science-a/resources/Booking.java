public class Booking {
    private int left;

    public Booking(int capacity) {
        left = capacity;
    }

    public int remaining() {
        return left;
    }

    public boolean book() {
        if (left <= 0) return false;
        left--;
        return true;
    }

    public static void main(String[] args) {
        Booking art = new Booking(2);
        Booking chess = new Booking(1);
        System.out.println("First: " + chess.book());
        System.out.println("Second: " + chess.book());
        System.out.println("Chess left: " + chess.remaining());
        System.out.println("Art left: " + art.remaining());
    }
}
