import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;

public class StudentScholarshipSystem {
    static class Student {
        String name;
        int yearLevel;
        int units;
        double feePerUnit;
        double averageGrade;
        double familyIncome;

        Student(String name, int yearLevel, int units, double feePerUnit,
                double averageGrade, double familyIncome) {
            this.name = name;
            this.yearLevel = yearLevel;
            this.units = units;
            this.feePerUnit = feePerUnit;
            this.averageGrade = averageGrade;
            this.familyIncome = familyIncome;
        }

        double calculateTuition() {
            return units * feePerUnit;
        }

        double calculateScholarship() {
            double tuition = calculateTuition();
            if (averageGrade >= 95) {
                return tuition;
            } else if (averageGrade >= 90) {
                return tuition * 0.50;
            }
            return 0;
        }

        double calculateAssistance() {
            return familyIncome <= 20000 ? calculateTuition() * 0.10 : 0;
        }

        void displayReport() {
            double tuition = calculateTuition();
            double scholarship = calculateScholarship();
            double assistance = calculateAssistance();
            double totalDiscount = scholarship + assistance;
            double finalBalance = tuition - totalDiscount;
            String status = averageGrade >= 90
                    ? "Qualified for Scholarship"
                    : "Not Qualified for Scholarship";

            System.out.println("Student Name: " + name);
            System.out.printf("Tuition Fee: %,.2f%n", tuition);
            System.out.printf("Academic Scholarship: %,.2f%n", scholarship);
            System.out.printf("Financial Assistance: %,.2f%n", assistance);
            System.out.printf("Total Discount: %,.2f%n", totalDiscount);
            System.out.printf("Final Balance: %,.2f%n", finalBalance);
            System.out.println("Status: " + status);
        }
    }

    public static void main(String[] args) {
        try (BufferedReader reader = new BufferedReader(new FileReader("students.csv"))) {
            reader.readLine();
            Map<String, String> studentData = new HashMap<>();
            String line;
            while ((line = reader.readLine()) != null) {
                String[] parts = line.split(",", 2);
                if (parts.length == 2) {
                    String label = parts[0].trim();
                    if (label.equals("Student Name") && !studentData.isEmpty()) {
                        createStudent(studentData).displayReport();
                        System.out.println();
                        studentData.clear();
                    }
                    studentData.put(label, parts[1].trim());
                }
            }

            if (!studentData.isEmpty()) {
                createStudent(studentData).displayReport();
            }
        } catch (IOException | NumberFormatException error) {
            System.out.println("Unable to read student data: " + error.getMessage());
        }
    }

    private static Student createStudent(Map<String, String> data) {
        return new Student(
                data.get("Student Name"),
                Integer.parseInt(data.get("Year Level")),
                Integer.parseInt(data.get("Number of Units")),
                Double.parseDouble(data.get("Fee Per Unit")),
                Double.parseDouble(data.get("Average Grade")),
                Double.parseDouble(data.get("Family Monthly Income"))
        );
    }
}
