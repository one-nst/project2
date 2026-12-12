import csv
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox

from gui1 import Ui_start
from gui2 import Ui_editCreate
from gui3 import Ui_updateGrade
from gui4 import Ui_createFile
from gui5 import Ui_summary

PROFESSORS_FILE: str = "professors.csv"
STUDENTS_FILE: str = "students.csv"
RESULT_LIST_FILE: str = "file_list.txt"
PROTECTED_FILES: set[str] = {"professors.csv", "students.csv"}
RESULT_HEADERS: list[str] = ["student_id", "last_name", "first_name", "score", "grade"]


def calculate_grade(score: float, highest_score: float) -> str:
    """Find the letter grade."""
    if score < 30:
        return "F"
    if score == highest_score:
        return "A"
    if score >= highest_score - 10:
        return "B"
    if score >= highest_score - 20:
        return "C"
    if score >= highest_score - 30:
        return "D"
    if score >= highest_score - 40:
        return "E"
    return "F"


def format_score(score_value: float) -> str:
    """Format the score number."""
    return str(int(score_value)) if score_value.is_integer() else str(score_value)


def is_valid_filename(file_name: str) -> bool:
    """Check if the file name is valid."""
    if not file_name:
        return False
    return all(
        character.isalnum() or character in {" ", "-", "_"}
        for character in file_name
    )


def load_csv(filename: str) -> list[dict[str, str]] | None:
    """Read rows from a CSV file."""
    try:
        with open(filename, mode="r", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            cleaned_rows: list[dict[str, str]] = []
            for row in reader:
                cleaned_row = {
                    column.strip().lower(): (value or "").strip()
                    for column, value in row.items()
                    if column is not None
                }
                if any(cleaned_row.values()):
                    cleaned_rows.append(cleaned_row)
            return cleaned_rows
    except FileNotFoundError:
        return None


def save_results(filename: str, result_rows: list[dict[str, str]]) -> None:
    """Save scores and grades to a CSV file."""
    if result_rows:
        highest_score = max(float(row["score"]) for row in result_rows)
        for row in result_rows:
            numeric_score = float(row["score"])
            row["score"] = format_score(numeric_score)
            row["grade"] = calculate_grade(numeric_score, highest_score)

    with open(filename, mode="w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=RESULT_HEADERS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(result_rows)


def list_result_files() -> list[str]:
    """Get the list of saved result files."""
    try:
        with open(RESULT_LIST_FILE, mode="r") as list_file:
            return [line.strip() for line in list_file if line.strip()]
    except (FileNotFoundError, OSError):
        return []


def add_result_file(result_name: str) -> None:
    """Add a new file name to the list."""
    if result_name not in list_result_files():
        with open(RESULT_LIST_FILE, mode="a") as list_file:
            list_file.write(f"{result_name}\n")


class GradesEditorApp:
    def __init__(self) -> None:
        """Set up the app controller."""
        self.current_window: QMainWindow | None = None

    def show_window(self, next_window: QMainWindow) -> None:
        """Open a window and close the old one."""
        previous_window = self.current_window
        self.current_window = next_window
        self.current_window.show()
        if previous_window is not None:
            previous_window.hide()
            previous_window.deleteLater()

    def start(self) -> None:
        """Open the login window."""
        self.show_window(LoginWindow(self))

    def show_file_select(self) -> None:
        """Open the file select window."""
        self.show_window(FileSelectWindow(self))

    def show_create_file(self) -> None:
        """Open the create file window."""
        self.show_window(CreateFileWindow(self))

    def show_update_grade(self, result_filename: str) -> None:
        """Open the update grade window."""
        self.show_window(UpdateGradeWindow(self, result_filename))

    def show_summary(self, result_filename: str) -> None:
        """Open the summary window."""
        self.show_window(SummaryWindow(self, result_filename))


class LoginWindow(QMainWindow, Ui_start):
    def __init__(self, controller: GradesEditorApp) -> None:
        """Set up the login window."""
        super().__init__()
        self.setupUi(self)
        self.controller = controller
        self.startButton.clicked.connect(self.check_login)

    def check_login(self) -> None:
        """Check the ID and PIN."""
        try:
            professor_id = self.inputUser.text().strip()
            professor_pin = self.inputPin.text().strip()

            if not professor_id or not professor_pin:
                QMessageBox.warning(self, "Missing Input", "Please enter both your ID and PIN.")
                return

            if not professor_id.isalnum():
                QMessageBox.warning(
                    self,
                    "Invalid ID",
                    "Professor ID must contain only letters and numbers.",
                )
                return

            if not professor_pin.isdigit():
                QMessageBox.warning(self, "Invalid PIN", "PIN must contain digits only.")
                self.inputPin.clear()
                return

            professors = load_csv(PROFESSORS_FILE)
            if professors is None:
                QMessageBox.critical(self, "File Missing", f"Could not find {PROFESSORS_FILE}.")
                return

            if not professors:
                QMessageBox.critical(self, "File Empty", f"{PROFESSORS_FILE} has no records.")
                return

            if "id" not in professors[0] or "pin" not in professors[0]:
                QMessageBox.critical(
                    self,
                    "Format Error",
                    f"{PROFESSORS_FILE} must contain 'id' and 'pin' columns.",
                )
                return

            for professor in professors:
                if professor["id"] == professor_id and professor["pin"] == professor_pin:
                    self.controller.show_file_select()
                    return

            QMessageBox.warning(self, "Login Failed", "Invalid ID or PIN. Please try again.")
            self.inputPin.clear()
        except (OSError, csv.Error, ValueError) as error:
            QMessageBox.critical(self, "File Error", f"Unable to read {PROFESSORS_FILE}:\n{error}")
        except Exception as error:
            QMessageBox.critical(self, "Unexpected Error", f"An error occurred:\n{error}")


class FileSelectWindow(QMainWindow, Ui_editCreate):
    def __init__(self, controller: GradesEditorApp) -> None:
        """Set up the file select window."""
        super().__init__()
        self.setupUi(self)
        self.controller = controller

        self.editCreateDrop.clear()
        self.editCreateDrop.addItem("Create a new file")
        for result_name in list_result_files():
            self.editCreateDrop.addItem(result_name)

        self.editCreateButton.clicked.connect(self.open_selected_option)

    def open_selected_option(self) -> None:
        """Open the chosen file option."""
        try:
            selected_option = self.editCreateDrop.currentText().strip()
            if selected_option == "Create a new file":
                self.controller.show_create_file()
            else:
                result_filename = f"{selected_option}.csv"
                if load_csv(result_filename) is None:
                    QMessageBox.warning(
                        self,
                        "File Not Found",
                        f"'{result_filename}' could not be found in the project folder.",
                    )
                    return
                self.controller.show_update_grade(result_filename)
        except (OSError, csv.Error) as error:
            QMessageBox.critical(self, "File Error", f"Could not open the selected file:\n{error}")
        except Exception as error:
            QMessageBox.critical(self, "Unexpected Error", f"An error occurred:\n{error}")


class CreateFileWindow(QMainWindow, Ui_createFile):
    def __init__(self, controller: GradesEditorApp) -> None:
        """Set up the create file window."""
        super().__init__()
        self.setupUi(self)
        self.controller = controller
        self.createFileButton.clicked.connect(self.create_new_file)

    def create_new_file(self) -> None:
        """Create a new results CSV file."""
        try:
            entered_name = self.createFileInputName.text().strip()
            if entered_name.lower().endswith(".csv"):
                entered_name = entered_name[:-4].strip()

            if not is_valid_filename(entered_name):
                QMessageBox.warning(
                    self,
                    "Invalid File Name",
                    "Enter a name using only letters, numbers, spaces, hyphens, or underscores.",
                )
                return

            result_filename = f"{entered_name}.csv"
            if result_filename.lower() in PROTECTED_FILES:
                QMessageBox.warning(
                    self,
                    "Protected File",
                    "That file name is reserved for read-only data. Choose another name.",
                )
                return

            with open(result_filename, mode="x", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=RESULT_HEADERS)
                writer.writeheader()

            add_result_file(entered_name)
            self.controller.show_update_grade(result_filename)
        except FileExistsError:
            QMessageBox.warning(
                self,
                "File Already Exists",
                "A results file with that name already exists. Please enter a different name.",
            )
        except OSError as error:
            QMessageBox.critical(self, "File Error", f"Could not create the file:\n{error}")
        except Exception as error:
            QMessageBox.critical(self, "Unexpected Error", f"An error occurred:\n{error}")


class UpdateGradeWindow(QMainWindow, Ui_updateGrade):
    def __init__(self, controller: GradesEditorApp, result_filename: str) -> None:
        """Set up the update grade window."""
        super().__init__()
        self.setupUi(self)
        self.controller = controller
        self.result_filename = result_filename
        self.current_student: dict[str, str] | None = None

        self.updateGradeStudenSearch.clicked.connect(self.search_student)
        self.updateGradeButton.clicked.connect(self.update_score)
        self.updateGradeSummaryButton.clicked.connect(self.open_summary)
        self.updateGradeExitButton.clicked.connect(QApplication.quit)

    def display_student(
        self,
        student_id: str = "***",
        last_name: str = "***",
        first_name: str = "***",
        score: str = "***",
        grade: str = "**",
    ) -> None:
        """Show student info on the screen."""
        details_text = (
            "Student Details:\n\n"
            f"Student ID - {student_id}\n"
            f"Last Name: {last_name}\n"
            f"First Name: {first_name}\n"
            f"Score: {score}\n"
            f"Grade: {grade}"
        )
        self.updateGradeLabel2.setText(details_text)

    def search_student(self) -> None:
        """Find a student by ID."""
        try:
            student_id = self.updateGradeStudentInput.text().strip()
            if not student_id:
                QMessageBox.warning(self, "Missing ID", "Please enter a student ID.")
                return

            if not student_id.isdigit():
                QMessageBox.warning(self, "Invalid ID", "Student ID must contain digits only.")
                return

            result_rows = load_csv(self.result_filename) or []
            for student_row in result_rows:
                if student_row.get("student_id", "") == student_id:
                    self.current_student = student_row
                    self.display_student(
                        student_row.get("student_id", ""),
                        student_row.get("last_name", ""),
                        student_row.get("first_name", ""),
                        student_row.get("score", ""),
                        student_row.get("grade", ""),
                    )
                    self.updateGradeValueInput.clear()
                    return

            student_rows = load_csv(STUDENTS_FILE)
            if student_rows is None:
                QMessageBox.critical(self, "File Missing", f"Could not find {STUDENTS_FILE}.")
                return

            for student_row in student_rows:
                if student_row.get("student_id", "") == student_id:
                    self.current_student = {
                        "student_id": student_row.get("student_id", ""),
                        "last_name": student_row.get("last_name", ""),
                        "first_name": student_row.get("first_name", ""),
                        "score": "N/A",
                        "grade": "N/A",
                    }
                    self.display_student(
                        self.current_student["student_id"],
                        self.current_student["last_name"],
                        self.current_student["first_name"],
                        "N/A",
                        "N/A",
                    )
                    self.updateGradeValueInput.clear()
                    return

            self.current_student = None
            self.display_student()
            QMessageBox.warning(self, "Not Found", f"No student found with ID '{student_id}'.")
        except (OSError, csv.Error) as error:
            QMessageBox.critical(self, "File Error", f"Could not read student data:\n{error}")
        except Exception as error:
            QMessageBox.critical(self, "Unexpected Error", f"An error occurred:\n{error}")

    def update_score(self) -> None:
        """Save a new score for the student."""
        try:
            if self.current_student is None:
                QMessageBox.warning(self, "No Student Selected", "Search for a student first.")
                return

            score_input = self.updateGradeValueInput.text().strip()
            if not score_input:
                QMessageBox.warning(self, "Missing Score", "Please enter a score between 0 and 100.")
                return

            try:
                numeric_score = float(score_input)
            except ValueError:
                QMessageBox.warning(self, "Invalid Score", "Score must be a valid number.")
                return

            if not (0 <= numeric_score <= 100):
                QMessageBox.warning(self, "Invalid Score", "Score must be between 0 and 100.")
                return

            result_rows = load_csv(self.result_filename) or []
            student_found = False
            for student_row in result_rows:
                if student_row.get("student_id", "") == self.current_student["student_id"]:
                    student_row["score"] = format_score(numeric_score)
                    student_found = True
                    break

            if not student_found:
                result_rows.append(
                    {
                        "student_id": self.current_student["student_id"],
                        "last_name": self.current_student["last_name"],
                        "first_name": self.current_student["first_name"],
                        "score": format_score(numeric_score),
                        "grade": "",
                    }
                )

            save_results(self.result_filename, result_rows)

            for student_row in result_rows:
                if student_row.get("student_id", "") == self.current_student["student_id"]:
                    self.current_student = student_row
                    self.display_student(
                        student_row["student_id"],
                        student_row["last_name"],
                        student_row["first_name"],
                        student_row["score"],
                        student_row["grade"],
                    )
                    break

            self.updateGradeValueInput.clear()
            self.statusbar.showMessage("Score updated and saved.", 3000)
        except (OSError, csv.Error, ValueError) as error:
            QMessageBox.critical(self, "Save Error", f"Could not save updated score:\n{error}")
        except Exception as error:
            QMessageBox.critical(self, "Unexpected Error", f"An error occurred:\n{error}")

    def open_summary(self) -> None:
        """Go to the summary window."""
        self.controller.show_summary(self.result_filename)


class SummaryWindow(QMainWindow, Ui_summary):
    def __init__(self, controller: GradesEditorApp, result_filename: str) -> None:
        """Set up the summary window."""
        super().__init__()
        self.setupUi(self)
        self.controller = controller
        self.result_filename = result_filename
        self.summaryButton.clicked.connect(self.save_and_exit)
        self.load_summary()

    def load_summary(self) -> None:
        """Count grades and show the summary."""
        try:
            result_rows = load_csv(self.result_filename) or []
            save_results(self.result_filename, result_rows)

            grade_counts: dict[str, int] = {letter: 0 for letter in ["A", "B", "C", "D", "E", "F"]}
            for student_row in result_rows:
                letter_grade = student_row.get("grade", "").strip()
                if letter_grade in grade_counts:
                    grade_counts[letter_grade] += 1

            summary_text = (
                "Summary of the Results\n\n"
                f"Grade A - {grade_counts['A']}\n"
                f"Grade B - {grade_counts['B']}\n"
                f"Grade C - {grade_counts['C']}\n"
                f"Grade D - {grade_counts['D']}\n"
                f"Grade E - {grade_counts['E']}\n"
                f"Grade F - {grade_counts['F']}\n\n"
                f"Total Students: {len(result_rows)}"
            )
            self.summaryLabel1.setText(summary_text)
        except (OSError, csv.Error, ValueError) as error:
            QMessageBox.critical(self, "Summary Error", f"Could not generate summary:\n{error}")

    def save_and_exit(self) -> None:
        """Save the file and close the app."""
        try:
            result_rows = load_csv(self.result_filename) or []
            save_results(self.result_filename, result_rows)
        except (OSError, csv.Error, ValueError) as error:
            QMessageBox.critical(self, "Save Error", f"Could not save results before exiting:\n{error}")
        finally:
            QApplication.quit()