// LinkedListDemo.java
import java.util.LinkedList;

public class App {
    public static void main(String[] args) {
        // Create a LinkedList of Strings
        LinkedList<String> list = new LinkedList<>();

        // Adding elements
        list.add("Apple");
        list.add("Banana");
        list.add("Cherry");
        list.add("Date");

        System.out.println("Initial LinkedList: " + list);

        // Adding element at specific position
        list.add(2, "Mango");
        System.out.println("After adding Mango at index 2: " + list);

        // Removing an element
        list.remove("Banana");
        System.out.println("After removing Banana: " + list);

        // Accessing elements
        System.out.println("First element: " + list.getFirst());
        System.out.println("Last element: " + list.getLast());

        // Iterating through the list
        System.out.println("Iterating through LinkedList:");
        for (String fruit : list) {
            System.out.println(fruit);
        }
    }
}
