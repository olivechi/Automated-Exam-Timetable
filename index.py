import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set

SLOTS = [
    'Monday Morning',
    'Monday Afternoon',
    'Tuesday Morning',
    'Tuesday Afternoon',
]


def normalize_course(course: str) -> str:
    return course.strip().upper().replace(' ', '')


def normalize_student(name: str) -> str:
    return name.strip().title()


class ExamScheduler:
    def __init__(self):
        self.courses: Set[str] = set()
        self.students: Dict[str, Set[str]] = {}
        self.conflicts: Dict[str, Set[str]] = {}
        self.timetable: Dict[str, List[str]] = {}
        self.data_file = Path('timetable_data.json')

    def add_course(self, course: str) -> bool:
        course_key = normalize_course(course)
        if not course_key:
            return False
        if course_key in self.courses:
            return False
        self.courses.add(course_key)
        return True

    def register_student(self, student_name: str, course_list: List[str]) -> bool:
        name = normalize_student(student_name)
        if not name or not course_list:
            return False
        normalized_courses = {normalize_course(c) for c in course_list if normalize_course(c)}
        if not normalized_courses:
            return False

        for course in normalized_courses:
            self.courses.add(course)

        self.students[name] = normalized_courses
        return True

    def detect_conflicts(self) -> Dict[str, Set[str]]:
        conflicts: Dict[str, Set[str]] = defaultdict(set)
        course_students: Dict[str, Set[str]] = defaultdict(set)

        for student, courses in self.students.items():
            for course in courses:
                course_students[course].add(student)

        course_list = sorted(self.courses)
        for i, course_a in enumerate(course_list):
            for course_b in course_list[i + 1:]:
                shared_students = course_students[course_a] & course_students[course_b]
                if shared_students:
                    conflicts[course_a].add(course_b)
                    conflicts[course_b].add(course_a)

        self.conflicts = {course: set(neighbors) for course, neighbors in conflicts.items()}
        return self.conflicts

    def generate_timetable(self) -> bool:
        if not self.courses:
            self.timetable = {}
            return False

        self.detect_conflicts()
        assignment: Dict[str, str] = {}
        course_list = sorted(self.courses)

        for course in course_list:
            used_slots = {assignment[neighbor] for neighbor in self.conflicts.get(course, set()) if neighbor in assignment}
            slot = next((s for s in SLOTS if s not in used_slots), None)
            if slot is None:
                self.timetable = {}
                return False
            assignment[course] = slot

        timetable: Dict[str, List[str]] = {slot: [] for slot in SLOTS}
        for course, slot in assignment.items():
            timetable[slot].append(course)

        self.timetable = {slot: sorted(courses) for slot, courses in timetable.items()}
        return True

    def get_conflict_pairs(self) -> List[str]:
        pairs = set()
        for course, neighbors in self.conflicts.items():
            for neighbor in neighbors:
                pair = tuple(sorted((course, neighbor)))
                pairs.add(pair)
        return [f"{a} - {b}" for a, b in sorted(pairs)]

    def to_dict(self) -> Dict[str, object]:
        return {
            'courses': sorted(self.courses),
            'students': {student: sorted(courses) for student, courses in self.students.items()},
        }

    def save_data(self) -> bool:
        try:
            self.data_file.write_text(json.dumps(self.to_dict(), indent=2), encoding='utf-8')
            return True
        except OSError:
            return False

    def load_data(self) -> bool:
        if not self.data_file.exists():
            return False
        try:
            raw = self.data_file.read_text(encoding='utf-8')
            data = json.loads(raw)
            self.courses = {normalize_course(c) for c in data.get('courses', []) if normalize_course(c)}
            self.students = {
                normalize_student(name): {normalize_course(c) for c in courses if normalize_course(c)}
                for name, courses in data.get('students', {}).items()
            }
            return True
        except (OSError, json.JSONDecodeError):
            return False

    def format_timetable(self) -> str:
        if not self.timetable:
            return 'No timetable generated yet. Run Generate Timetable first.'

        lines = []
        for slot in SLOTS:
            lines.append(slot)
            if self.timetable.get(slot):
                for course in self.timetable[slot]:
                    lines.append(f'  {course}')
            else:
                lines.append('  (no exams)')
            lines.append('')
        return '\n'.join(lines).strip()

    def format_conflicts(self) -> str:
        if not self.conflicts:
            return 'No conflicts detected.'
        pairs = self.get_conflict_pairs()
        return '\n'.join(pairs)

    def show_courses(self) -> str:
        if not self.courses:
            return 'No courses added yet.'
        return '\n'.join(sorted(self.courses))

    def show_students(self) -> str:
        if not self.students:
            return 'No students registered yet.'
        lines = []
        for student in sorted(self.students):
            courses = ', '.join(sorted(self.students[student]))
            lines.append(f'{student}: {courses}')
        return '\n'.join(lines)


def prompt_courses() -> List[str]:
    print('Enter course codes separated by commas (example: MTH101, PHY101):')
    raw = input('> ').strip()
    if not raw:
        return []
    return [course.strip() for course in raw.split(',') if course.strip()]


def main() -> None:
    scheduler = ExamScheduler()
    print('Automated Exam Timetable Generator')
    print('----------------------------------')

    while True:
        print('\nAvailable commands:')
        print('1. Add Course')
        print('2. Register Student')
        print('3. Detect Conflict')
        print('4. Generate Timetable')
        print('5. Timetable Report')
        print('6. Show Courses and Students')
        print('7. Load Example Data')
        print('8. Save Data')
        print('9. Load Data')
        print('10. Exit')
        choice = input('\nChoose an option (1-10): ').strip()

        if choice == '1':
            course = input('Course code: ').strip()
            if scheduler.add_course(course):
                print(f'Added course: {normalize_course(course)}')
            else:
                print('Course was invalid or already exists.')

        elif choice == '2':
            name = input('Student name: ').strip()
            course_list = prompt_courses()
            if scheduler.register_student(name, course_list):
                print(f'Registered {normalize_student(name)} with {len(course_list)} courses.')
            else:
                print('Registration failed. Provide a valid name and at least one course.')

        elif choice == '3':
            scheduler.detect_conflicts()
            print('\nDetected conflicts:')
            print(scheduler.format_conflicts())

        elif choice == '4':
            success = scheduler.generate_timetable()
            if success:
                print('Timetable generated successfully.')
            else:
                print('Unable to generate timetable with the current course conflicts and available slots.')

        elif choice == '5':
            print('\nTimetable report:')
            print(scheduler.format_timetable())

        elif choice == '6':
            print('\nCourses:')
            print(scheduler.show_courses())
            print('\nStudents:')
            print(scheduler.show_students())

        elif choice == '7':
            scheduler = ExamScheduler()
            scheduler.register_student('Student A', ['MTH101', 'PHY101'])
            scheduler.register_student('Student B', ['PHY101', 'CSC101'])
            scheduler.register_student('Student C', ['CSC101', 'ENG101'])
            print('Loaded example data with courses and students.')

        elif choice == '8':
            if scheduler.save_data():
                print(f'Data saved to {scheduler.data_file}')
            else:
                print('Failed to save data.')

        elif choice == '9':
            if scheduler.load_data():
                print(f'Data loaded from {scheduler.data_file}')
            else:
                print('Failed to load data. Ensure the file exists and contains valid JSON.')

        elif choice == '10':
            print('Goodbye.')
            sys.exit(0)

        else:
            print('Invalid choice. Please select a number from 1 to 10.')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nInterrupted. Exiting.')
        sys.exit(0)
