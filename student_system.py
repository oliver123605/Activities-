import csv


def calculate_student(row):
    name = row[0]
    year_level = int(row[1])
    units = int(row[2])
    fee_per_unit = float(row[3])
    average_grade = float(row[4])
    family_income = float(row[5])

    tuition_fee = units * fee_per_unit

    if average_grade >= 95:
        scholarship = tuition_fee
    elif average_grade >= 90:
        scholarship = tuition_fee * 0.50
    else:
        scholarship = 0

    assistance = tuition_fee * 0.10 if family_income <= 20000 else 0
    total_discount = scholarship + assistance
    final_balance = tuition_fee - total_discount
    qualified = average_grade >= 90

    return {
        "name": name,
        "year_level": year_level,
        "tuition_fee": tuition_fee,
        "scholarship": scholarship,
        "assistance": assistance,
        "total_discount": total_discount,
        "final_balance": final_balance,
        "qualified": qualified,
    }


def display_report(student):
    print(f"Student Name: {student['name']}")
    print(f"Tuition Fee: {student['tuition_fee']:,.2f}")
    print(f"Academic Scholarship: {student['scholarship']:,.2f}")
    print(f"Financial Assistance: {student['assistance']:,.2f}")
    print(f"Total Discount: {student['total_discount']:,.2f}")
    print(f"Final Balance: {student['final_balance']:,.2f}")
    status = "Qualified for Scholarship" if student["qualified"] else "Not Qualified for Scholarship"
    print(f"Status: {status}")


def main():
    with open("students.csv", newline="") as file:
        reader = csv.DictReader(file)
        student_records = []
        student_data = {}
        for row in reader:
            label = row["Label"]
            value = row["Value"]
            if label == "Student Name" and student_data:
                student_records.append(student_data)
                student_data = {}
            student_data[label] = value

    if student_data:
        student_records.append(student_data)

    for index, student_data in enumerate(student_records):
        student_row = [
            student_data["Student Name"],
            student_data["Year Level"],
            student_data["Number of Units"],
            student_data["Fee Per Unit"],
            student_data["Average Grade"],
            student_data["Family Monthly Income"],
        ]
        student = calculate_student(student_row)
        if index > 0:
            print()
        display_report(student)


if __name__ == "__main__":
    main()
