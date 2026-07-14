from sqlalchemy import Column, Integer, String, ForeignKey, Table, create_engine
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.ext.declarative import declarative_base

# 1. Cấu hình Database
SQLALCHEMY_DATABASE_URL = "sqlite:///./sql_app.db" # Sử dụng SQLite file để dễ kiểm tra
# SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:" # Sử dụng SQLite trong bộ nhớ cho ví dụ nhanh

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# 2. Bảng trung gian cho quan hệ Nhiều - Nhiều (Student - Course)
student_course = Table(
    "student_course",
    Base.metadata,
    Column("student_id", Integer, ForeignKey("students.id"), primary_key=True),
    Column("course_id", Integer, ForeignKey("courses.id"), primary_key=True)
)

# 3. Khai báo các Model (Đã sửa lỗi)
class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    # Cấu hình liên kết đến Student (Đã sửa lỗi back_populates)
    # Lỗi cũ: back_populates="department_id"
    # Sửa: back_populates="department" (Trỏ tới thuộc tính relationship 'department' trong Student)
    students = relationship("Student", back_populates="department")


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)

    # Thiết lập khóa ngoại trỏ về Department
    department_id = Column(Integer, ForeignKey("departments.id"))
    department = relationship("Department", back_populates="students")

    # Quan hệ 1 - 1 với Profile (Đã sửa lỗi uselist=False)
    # Lỗi cũ: Thiếu uselist=False
    # Sửa: Thêm uselist=False để đảm bảo 1-1 ở tầng ORM
    profile = relationship("Profile", back_populates="student", uselist=False)

    # Quan hệ N - N với Course (Đã sửa lỗi thiếu secondary)
    # Lỗi cũ: Thiếu secondary=student_course
    # Sửa: Thêm secondary=student_course để chỉ định bảng trung gian
    courses = relationship("Course", secondary=student_course, back_populates="students")

class Profile(Base):
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, index=True)
    bio = Column(String(255))

    # Khóa ngoại liên kết 1-1 với Student (Đã sửa lỗi thiếu unique=True)
    # Lỗi cũ: Thiếu unique=True
    # Sửa: Thêm unique=True để đảm bảo 1-1 ở tầng DB
    student_id = Column(Integer, ForeignKey("students.id"), unique=True)
    student = relationship("Student", back_populates="profile")

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)

    # Quan hệ N - N với Student (Đã sửa lỗi thiếu secondary)
    # Lỗi cũ: Thiếu secondary=student_course
    # Sửa: Thêm secondary=student_course để chỉ định bảng trung gian
    students = relationship("Student", secondary=student_course, back_populates="courses")

# 4. Hàm trợ giúp để lấy database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 5. Hàm tạo bảng
def create_tables():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

# 6. Hàm kiểm tra các quan hệ
def test_relationships():
    db = SessionLocal()
    try:
        print("\n--- Initializing Data ---")
        # Create some data to test relationships
        dept_it = Department(name="Information Technology")
        dept_cs = Department(name="Computer Science")
        db.add_all([dept_it, dept_cs])
        db.commit()
        db.refresh(dept_it)
        db.refresh(dept_cs)
        print(f"Created departments: {dept_it.name}, {dept_cs.name}")

        student1 = Student(name="Alice", department=dept_it)
        student2 = Student(name="Bob", department=dept_it)
        student3 = Student(name="Charlie", department=dept_cs)
        db.add_all([student1, student2, student3])
        db.commit()
        db.refresh(student1)
        db.refresh(student2)
        db.refresh(student3)
        print(f"Created students: {student1.name} ({dept_it.name}), {student2.name} ({dept_it.name}), {student3.name} ({dept_cs.name})")


        profile1 = Profile(bio="Alice's bio", student=student1)
        profile2 = Profile(bio="Bob's bio", student=student2)
        db.add_all([profile1, profile2])
        db.commit()
        db.refresh(profile1)
        db.refresh(profile2)
        print(f"Created profiles for {student1.name} and {student2.name}")

        course1 = Course(title="Introduction to Programming")
        course2 = Course(title="Database Systems")
        course3 = Course(title="Web Development")
        db.add_all([course1, course2, course3])
        db.commit()
        db.refresh(course1)
        db.refresh(course2)
        db.refresh(course3)
        print(f"Created courses: {course1.title}, {course2.title}, {course3.title}")

        # Assign courses
        student1.courses.append(course1)
        student1.courses.append(course2)
        student2.courses.append(course2)
        student3.courses.append(course3)
        db.add_all([student1, student2, student3]) # Add again to ensure changes are tracked
        db.commit()
        db.refresh(student1)
        db.refresh(student2)
        db.refresh(student3)
        print(f"{student1.name} enrolled in: {[c.title for c in student1.courses]}")
        print(f"{student2.name} enrolled in: {[c.title for c in student2.courses]}")
        print(f"{student3.name} enrolled in: {[c.title for c in student3.courses]}")


        print("\n--- Testing Relationships ---")

        # Test 1-N (Department -> Students)
        print(f"\n--- Testing 1-N (Department <-> Student) ---")
        it_dept_from_db = db.query(Department).filter_by(name="Information Technology").first()
        if it_dept_from_db:
            print(f"Department '{it_dept_from_db.name}' has students: {[s.name for s in it_dept_from_db.students]}")
        else:
            print("Department 'Information Technology' not found.")

        alice_from_db = db.query(Student).filter_by(name="Alice").first()
        if alice_from_db and alice_from_db.department:
            print(f"Student '{alice_from_db.name}' belongs to department: {alice_from_db.department.name}")
        else:
            print(f"Student '{alice_from_db.name}' or its department not found.")


        # Test 1-1 (Student -> Profile)
        print(f"\n--- Testing 1-1 (Student <-> Profile) ---")
        alice_from_db = db.query(Student).filter_by(name="Alice").first()
        if alice_from_db and alice_from_db.profile:
            print(f"Student '{alice_from_db.name}' profile bio: {alice_from_db.profile.bio}")
        else:
            print(f"Student '{alice_from_db.name}' or its profile not found.")

        profile1_from_db = db.query(Profile).filter_by(bio="Alice's bio").first()
        if profile1_from_db and profile1_from_db.student:
            print(f"Profile '{profile1_from_db.bio}' belongs to student: {profile1_from_db.student.name}")
        else:
            print(f"Profile '{profile1_from_db.bio}' or its student not found.")

        # Try to assign another profile to student1 (should fail due to unique constraint)
        print("\n--- Attempting to create a second profile for Alice (Expected to FAIL) ---")
        try:
            profile_fail = Profile(bio="Another bio for Alice", student=alice_from_db)
            db.add(profile_fail)
            db.commit()
            print("ERROR: Successfully created a second profile for Alice. 1-1 constraint failed.")
        except Exception as e:
            db.rollback()
            print(f"SUCCESS: As expected, adding a second profile for Alice failed due to unique constraint: {type(e).__name__}: {e}")


        # Test N-N (Student -> Courses)
        print(f"\n--- Testing N-N (Student <-> Course) ---")
        alice_from_db = db.query(Student).filter_by(name="Alice").first()
        if alice_from_db:
            print(f"Student '{alice_from_db.name}' enrolled in courses: {[c.title for c in alice_from_db.courses]}")

        course_db_systems = db.query(Course).filter_by(title="Database Systems").first()
        if course_db_systems:
            print(f"Course '{course_db_systems.title}' has enrolled students: {[s.name for s in course_db_systems.students]}")

    except Exception as e:
        db.rollback()
        print(f"\nAn unexpected error occurred during testing: {type(e).__name__}: {e}")
    finally:
        db.close()
        print("\nDatabase session closed.")


if __name__ == "__main__":
    create_tables()
    test_relationships()