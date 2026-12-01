"""
Program: Hostel_Management.py

Author: Anderson Chung, Ching Jia Min, Lai Hong Ray, Alfred Yeow, Jeston Tan

Last date modified: 24/11/2026

Purpose:
    A console-based Hostel Management System for hostel wardens. It manages
    student registration and room allocation (rooms 101-105, two students
    each), maintenance requests, visitor logs, student complaints, and a
    hostel summary report.

Input:
    Menu choices, student IDs, names, room numbers, check-in dates,
    maintenance / complaint details and visitor details.

Output:
    Room availability tables, record listings, validation messages and the
    summary report.

Data files (comma-separated, created automatically in the program folder):
    hostel_records.txt : student_id,name,room_no,check_in_date
    maintenance.txt    : request_id,room_no,description,status
    visitors.txt       : visitor_name,student_id,visit_date,time_in
    complaints.txt     : complaint_id,student_id,description,status
    hostel_report.txt  : the latest generated summary report

Modules used: datetime, os
"""

import datetime
import os

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------
STUDENT_FILE = "hostel_records.txt"
MAINTENANCE_FILE = "maintenance.txt"
VISITOR_FILE = "visitors.txt"
COMPLAINT_FILE = "complaints.txt"
REPORT_FILE = "hostel_report.txt"

ROOM_NUMBERS = ["101", "102", "103", "104", "105"]
ROOM_CAPACITY = 2                                   # students per room
TOTAL_CAPACITY = len(ROOM_NUMBERS) * ROOM_CAPACITY  # 10 beds in total
VALID_STATUSES = ("Pending", "Resolved")
DATE_FORMAT = "%Y-%m-%d"
TIME_FORMAT = "%H:%M:%S"


# ----------------------------------------------------------------------------
# File R/W Functions
# ----------------------------------------------------------------------------
def read_records(filename, field_count):
    """Read a comma-separated file and return a list of records (lists).

    Returns an empty list if the file does not exist yet. Lines that do not
    have exactly `field_count` fields are skipped as corrupt.
    """
    records = []
    if not os.path.exists(filename):
        return records
    try:
        with open(filename, "r", encoding="utf-8") as file:
            for line in file:
                fields = line.strip().split(",")
                if len(fields) == field_count:
                    records.append(fields)
    except IOError:
        print(f"[Error] Could not read '{filename}'.")
    return records


def append_record(filename, fields):
    """Append one record (list of strings) to a file. Return True on success."""
    try:
        with open(filename, "a", encoding="utf-8") as file:
            file.write(",".join(fields) + "\n")
        return True
    except IOError:
        print(f"[Error] Could not write to '{filename}'.")
        return False


def write_records(filename, records):
    """Overwrite a file with a list of records. Return True on success."""
    try:
        with open(filename, "w", encoding="utf-8") as file:
            for fields in records:
                file.write(",".join(fields) + "\n")
        return True
    except IOError:
        print(f"[Error] Could not write to '{filename}'.")
        return False


# ----------------------------------------------------------------------------
# Input and display helpers
# ----------------------------------------------------------------------------
def get_valid_input(prompt, validate):
    """Keep asking until `validate(text)` returns an empty string (valid).

    `validate` receives the cleaned text and returns "" if it is acceptable,
    otherwise an error message that is shown before asking again.
    """
    while True:
        # split()/join() trims the ends and collapses repeated spaces
        text = " ".join(input(prompt).split())
        error = validate(text)
        if not error:
            return text
        print(f"[Error] {error}")


def print_table(headers, widths, rows):
    """Print a table. `widths` gives the width of every column except the last."""

    def format_row(cells):
        parts = [f"{cell:<{width}}" for cell, width in zip(cells[:-1], widths)]
        parts.append(cells[-1])
        return " | ".join(parts)

    header_line = format_row(headers)
    print(header_line)
    print("-" * len(header_line))
    for row in rows:
        print(format_row(row))
    print("-" * len(header_line))


def run_submenu(title, options, handlers):
    """Show a sub-menu repeatedly until the last option (Back) is chosen.

    `options` is the list of menu texts; `handlers` maps a choice such as "1"
    to the function that performs it.
    """
    back_choice = str(len(options))
    while True:
        print(f"\n--- {title} ---")
        for number, text in enumerate(options, start=1):
            print(f"{number}. {text}")
        choice = input(f"Enter choice (1-{len(options)}): ").strip()

        if choice == back_choice:
            return
        elif choice in handlers:
            handlers[choice]()
        else:
            print(f"[Error] Invalid choice! Please enter 1-{len(options)}.")


# ----------------------------------------------------------------------------
# Validators: each returns "" when valid, otherwise an error message
# ----------------------------------------------------------------------------
def validate_text(text):
    """Text must not be empty and must not contain a comma (the file delimiter)."""
    if text == "":
        return "This field cannot be empty."
    if "," in text:
        return "Commas are not allowed (they separate the fields in the data files)."
    return ""


def validate_name(text):
    """A name must be valid text and contain at least one letter."""
    error = validate_text(text)
    if error:
        return error
    if not any(char.isalpha() for char in text):
        return "Name must contain at least one letter."
    return ""


def validate_student_id(text):
    """Student ID must be digits only (leading zeros allowed, e.g. 0393718)."""
    error = validate_text(text)
    if error:
        return error
    if not text.isdigit():
        return "Student ID must contain digits only (e.g., 0393718)."
    return ""


def student_exists(student_id):
    """Return True if the student ID is currently registered in the hostel."""
    for record in read_records(STUDENT_FILE, 4):
        if record[0] == student_id:
            return True
    return False


def validate_new_student_id(text):
    """Student ID must be well-formed and not already registered."""
    error = validate_student_id(text)
    if error:
        return error
    if student_exists(text):
        return f"Student ID {text} is already registered!"
    return ""


def validate_registered_student(text):
    """Student ID must be well-formed and currently registered."""
    error = validate_student_id(text)
    if error:
        return error
    if not student_exists(text):
        return f"Student ID {text} is not registered in the hostel records."
    return ""


def validate_room(text):
    """Room number must be one of the five predefined rooms."""
    if text not in ROOM_NUMBERS:
        return f"Invalid room number! Choose from {ROOM_NUMBERS[0]} to {ROOM_NUMBERS[-1]}."
    return ""


def validate_available_room(text, rooms):
    """Room number must exist and still have a free bed."""
    error = validate_room(text)
    if error:
        return error
    if len(rooms[text]) >= ROOM_CAPACITY:
        return f"Room {text} is already at maximum capacity ({ROOM_CAPACITY} students)."
    return ""


def validate_unique_id(text, filename):
    """A request / complaint ID must be valid text, have no spaces and be unused."""
    error = validate_text(text)
    if error:
        return error
    if " " in text:
        return "ID cannot contain spaces."
    for record in read_records(filename, 4):
        if record[0].upper() == text.upper():    # IDs are not case-sensitive
            return f"ID '{text}' already exists! Please enter a unique ID."
    return ""


def validate_status(text):
    """Status must be Pending or Resolved (capital letters do not matter)."""
    if text.capitalize() not in VALID_STATUSES:
        return "Status must be either Pending or Resolved."
    return ""


def validate_date(text):
    """Date must be YYYY-MM-DD and not in the future. Blank means today."""
    if text == "":
        return ""
    try:
        entered = datetime.datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        return "Invalid date! Use the format YYYY-MM-DD (e.g., 2026-11-24)."
    if entered > datetime.date.today():
        return "Check-in date cannot be in the future."
    return ""


# ----------------------------------------------------------------------------
# Feature 1: Student Registration, Room Allocation and Check-Out
# ----------------------------------------------------------------------------
def load_rooms():
    """Load hostel_records.txt into a dictionary {room_no: [student dicts]}."""
    rooms = {room_no: [] for room_no in ROOM_NUMBERS}
    for student_id, name, room_no, check_in in read_records(STUDENT_FILE, 4):
        # Ignore unknown rooms and rooms that would exceed their capacity
        if room_no in rooms and len(rooms[room_no]) < ROOM_CAPACITY:
            rooms[room_no].append(
                {"student_id": student_id, "name": name, "check_in": check_in}
            )
    return rooms


def save_rooms(rooms):
    """Write every student in the rooms dictionary back to hostel_records.txt."""
    records = []
    for room_no, students in rooms.items():
        for student in students:
            records.append(
                [student["student_id"], student["name"], room_no, student["check_in"]]
            )
    return write_records(STUDENT_FILE, records)


def display_room_availability(rooms):
    """Print each room, its occupants and how many beds are free."""
    print("\n--- Room Availability Status ---")
    rows = []
    for room_no, students in rooms.items():
        free = ROOM_CAPACITY - len(students)
        occupants = ", ".join(s["name"] for s in students) if students else "None"
        if free == 0:
            status = "Full"
        else:
            status = f"Available ({free} slot{'s' if free > 1 else ''})"
        rows.append([room_no, occupants, status])
    print_table(["Room No", "Current Occupants", "Status"], [8, 34], rows)


def register_student(rooms):
    """Register a student: validate every input, then assign and save."""
    display_room_availability(rooms)
    student_id = get_valid_input(
        "Enter Student ID (e.g., 0393718): ", validate_new_student_id
    )
    name = get_valid_input("Enter Student Full Name: ", validate_name)
    room_no = get_valid_input(
        f"Enter Room Number to assign ({ROOM_NUMBERS[0]}-{ROOM_NUMBERS[-1]}): ",
        lambda text: validate_available_room(text, rooms),
    )
    date_text = get_valid_input(
        "Enter Check-In Date (YYYY-MM-DD, press Enter for today): ", validate_date
    )
    if date_text == "":
        check_in = datetime.date.today().strftime(DATE_FORMAT)
    else:
        # Re-format so 2026-1-5 is stored consistently as 2026-01-05
        check_in = datetime.datetime.strptime(date_text, DATE_FORMAT).strftime(DATE_FORMAT)

    rooms[room_no].append(
        {"student_id": student_id, "name": name, "check_in": check_in}
    )
    if save_rooms(rooms):
        print(f"\n[Success] {name} ({student_id}) assigned to Room {room_no}!")


def check_out_student(rooms, student_id):
    """Remove a student from their room and save. Report if the ID is unknown."""
    for room_no, students in rooms.items():
        for student in students:
            if student["student_id"] == student_id:
                students.remove(student)        # frees the bed immediately
                if save_rooms(rooms):
                    print(f"\n[Success] Student ID {student_id} has been checked out "
                          f"from Room {room_no}.")
                return
    print(f"\n[Error] Student ID {student_id} not found.")


def view_and_check_out(rooms):
    """List all students by room, then optionally check one out."""
    print("\n--- Student Records ---")
    total_students = 0
    for room_no, students in rooms.items():
        print(f"\nRoom {room_no}:")
        if not students:
            print("  (Empty)")
        for student in students:
            total_students += 1
            print(f"  - ID: {student['student_id']} | Name: {student['name']} "
                  f"| Check-In Date: {student['check_in']}")

    if total_students == 0:
        print("\nNo students currently checked into the hostel.")
        return

    answer = input("\nDo you want to check out a student? (y/n): ").strip().lower()
    if answer == "y":
        target_id = input("Enter Student ID to check out: ").strip()
        check_out_student(rooms, target_id)


def feature_one_students():
    """Feature 1 menu: register, view availability, view records / check out."""
    rooms = load_rooms()    # read hostel_records.txt once; kept in sync on every save
    handlers = {
        "1": lambda: register_student(rooms),
        "2": lambda: display_room_availability(rooms),
        "3": lambda: view_and_check_out(rooms),
    }
    options = [
        "Register Student & Allocate Room",
        "View Room Availability",
        "View Student Records & Check-Out",
        "Back to Main Menu",
    ]
    run_submenu("Feature 1: Student Registration & Room Allocation", options, handlers)


# ----------------------------------------------------------------------------
# Features 2 and 4: Maintenance and Complaint trackers share the same logic.
# Both store: id, reference (room / student ID), description, status.
# Only the settings below differ, so the code is written once.
# ----------------------------------------------------------------------------
MAINTENANCE = {
    "file": MAINTENANCE_FILE,
    "name": "Maintenance Request",
    "id_label": "Request ID",
    "id_example": "M001",
    "ref_prompt": f"Enter Room Number ({ROOM_NUMBERS[0]}-{ROOM_NUMBERS[-1]}): ",
    "ref_validator": validate_room,
    "headers": ["Req ID", "Room", "Description", "Status"],
    "widths": [10, 6, 30],
}

COMPLAINT = {
    "file": COMPLAINT_FILE,
    "name": "Complaint",
    "id_label": "Complaint ID",
    "id_example": "C001",
    "ref_prompt": "Enter Student ID: ",
    "ref_validator": validate_registered_student,
    "headers": ["C. ID", "Student ID", "Description", "Status"],
    "widths": [10, 12, 30],
}


def record_entry(tracker):
    """Record a new maintenance request or complaint with status Pending."""
    filename = tracker["file"]
    entry_id = get_valid_input(
        f"Enter {tracker['id_label']} (e.g., {tracker['id_example']}): ",
        lambda text: validate_unique_id(text, filename),
    ).upper()
    reference = get_valid_input(tracker["ref_prompt"], tracker["ref_validator"])
    description = get_valid_input("Enter Description: ", validate_text)

    if append_record(filename, [entry_id, reference, description, "Pending"]):
        print(f"\n[Success] {tracker['name']} {entry_id} recorded with status Pending!")


def view_entries(tracker):
    """Display every record of a tracker in a table."""
    print(f"\n--- {tracker['name']}s ---")
    records = read_records(tracker["file"], 4)
    if not records:
        print("No records found.")
        return
    print_table(tracker["headers"], tracker["widths"], records)


def update_entry_status(tracker):
    """Change the status of one record to Pending or Resolved."""
    filename = tracker["file"]
    records = read_records(filename, 4)
    if not records:
        print("No records found to update.")
        return

    target_id = input(f"Enter {tracker['id_label']} to update status: ").strip().upper()
    for record in records:
        if record[0].upper() == target_id:
            print(f"Current Status for {record[0]}: {record[3]}")
            new_status = get_valid_input(
                "Enter new status (Pending/Resolved): ", validate_status
            ).capitalize()
            record[3] = new_status
            if write_records(filename, records):
                print(f"[Success] Status of {record[0]} updated to {new_status}.")
            return
    print(f"[Error] {tracker['id_label']} {target_id} not found.")


def run_tracker_menu(feature_title, tracker):
    """Sub-menu shared by Feature 2 and Feature 4."""
    handlers = {
        "1": lambda: record_entry(tracker),
        "2": lambda: view_entries(tracker),
        "3": lambda: update_entry_status(tracker),
    }
    options = [
        f"Record {tracker['name']}",
        f"View All {tracker['name']}s & Status",
        f"Update {tracker['name']} Status",
        "Back to Main Menu",
    ]
    run_submenu(feature_title, options, handlers)


def feature_two_maintenance():
    """Feature 2: Maintenance Request Tracker."""
    run_tracker_menu("Feature 2: Maintenance Request Tracker", MAINTENANCE)


def feature_four_complaints():
    """Feature 4: Student Complaint Management."""
    run_tracker_menu("Feature 4: Student Complaint Management", COMPLAINT)


# ----------------------------------------------------------------------------
# Feature 3: Visitor Log System
# ----------------------------------------------------------------------------
VISITOR_HEADERS = ["Visitor Name", "Student ID", "Date", "Time In"]
VISITOR_WIDTHS = [20, 12, 12]


def record_visitor():
    """Record a visitor for a registered student, stamped with the current date/time."""
    visitor_name = get_valid_input("Enter Visitor Name: ", validate_name)
    student_id = get_valid_input(
        "Enter Student ID being visited: ", validate_registered_student
    )
    now = datetime.datetime.now()
    visit_date = now.strftime(DATE_FORMAT)
    time_in = now.strftime(TIME_FORMAT)

    if append_record(VISITOR_FILE, [visitor_name, student_id, visit_date, time_in]):
        print(f"\n[Success] Visitor {visitor_name} logged for Student ID "
              f"{student_id} at {time_in}.")


def view_visitors():
    """Display all visitor records."""
    print("\n--- All Visitor Records ---")
    records = read_records(VISITOR_FILE, 4)
    if not records:
        print("No visitor records found.")
        return
    print_table(VISITOR_HEADERS, VISITOR_WIDTHS, records)


def search_visitors():
    """Search visitor records by the Student ID that was visited."""
    records = read_records(VISITOR_FILE, 4)
    if not records:
        print("No visitor records found.")
        return

    search_id = input("Enter Student ID to search visitors: ").strip()
    matches = []
    for record in records:
        if record[1] == search_id:      # field 1 is the student ID
            matches.append(record)

    print(f"\n--- Visitors for Student ID: {search_id} ---")
    if not matches:
        print("No visitors found for this Student ID.")
    else:
        print_table(VISITOR_HEADERS, VISITOR_WIDTHS, matches)


def feature_three_visitors():
    """Feature 3: Visitor Log System."""
    handlers = {
        "1": record_visitor,
        "2": view_visitors,
        "3": search_visitors,
    }
    options = [
        "Record Visitor Details",
        "View All Visitor Records",
        "Search Visitor Records by Student ID",
        "Back to Main Menu",
    ]
    run_submenu("Feature 3: Visitor Log System", options, handlers)


# ----------------------------------------------------------------------------
# Feature 5: Hostel Summary Report
# ----------------------------------------------------------------------------
def count_pending(filename):
    """Count the records in a maintenance / complaint file whose status is Pending."""
    count = 0
    for record in read_records(filename, 4):
        if record[3].strip().lower() == "pending":   # tolerant of old lowercase data
            count += 1
    return count


def build_report_text(residents, available, pending_maintenance, pending_complaints):
    """Return the summary report as one formatted string."""
    line = "=" * 42
    lines = [
        line,
        "HOSTEL SUMMARY REPORT".center(42),
        line,
        "Date Generated".ljust(30) + ": " + datetime.datetime.now().strftime(
            f"{DATE_FORMAT} {TIME_FORMAT}"),
    ]
    details = [
        ("Total Current Residents", residents),
        ("Available Hostel Spaces", available),
        ("Pending Maintenance Requests", pending_maintenance),
        ("Pending Student Complaints", pending_complaints),
    ]
    for label, value in details:
        lines.append(label.ljust(30) + ": " + str(value))
    lines.append(line)
    return "\n".join(lines) + "\n"


def feature_five_report():
    """Feature 5: display the summary report and save it to hostel_report.txt."""
    print("\n--- Feature 5: Generate Hostel Summary Report ---")
    rooms = load_rooms()
    residents = sum(len(students) for students in rooms.values())
    available = TOTAL_CAPACITY - residents

    report = build_report_text(
        residents,
        available,
        count_pending(MAINTENANCE_FILE),
        count_pending(COMPLAINT_FILE),
    )
    print()
    print(report, end="")

    try:
        with open(REPORT_FILE, "w", encoding="utf-8") as file:
            file.write(report)
        print(f"[Success] Summary report saved to '{REPORT_FILE}'.")
    except IOError:
        print("[Error] Could not write the summary report to file.")


# ----------------------------------------------------------------------------
# Main menu
# ----------------------------------------------------------------------------
def main():
    """Display the main menu repeatedly until the user chooses Exit."""
    while True:
        print("\n" + "=" * 42)
        print("   TAYLOR'S HOSTEL MANAGEMENT SYSTEM")
        print("=" * 42)
        print("1. Student Registration & Room Allocation")
        print("2. Maintenance Request Tracker")
        print("3. Visitor Log System")
        print("4. Student Complaint Management")
        print("5. Generate Hostel Summary Report")
        print("6. Exit")
        print("=" * 42)

        choice = input("Enter your choice (1-6): ").strip()

        if choice == "1":
            feature_one_students()
        elif choice == "2":
            feature_two_maintenance()
        elif choice == "3":
            feature_three_visitors()
        elif choice == "4":
            feature_four_complaints()
        elif choice == "5":
            feature_five_report()
        elif choice == "6":
            print("\nExiting Hostel Management System. Goodbye!")
            break
        else:
            print("\n[Error] Invalid choice! Please enter a number between 1 and 6.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C / Ctrl+D / Ctrl+Z: exit cleanly (records are saved as they are entered)
        print("\n\nProgram interrupted. Exiting safely. Goodbye!")
