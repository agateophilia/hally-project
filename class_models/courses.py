class Course:
    def init(self, course_id, title, capacity, teacher, day, time, content=None, exam=None, students=None, scores=None):
        self.course_id = course_id
        self.title = title
        self.capacity = capacity
        self.teacher = teacher
        self.day = day
        self.time = time
        self.content = content
        self.exam = exam 
        self.students = students if students else []
        self.scores = scores if scores else {}  

    def to_dict(self):
        return {
            "course_id": self.course_id,
            "title": self.title,
            "capacity": self.capacity,
            "teacher": self.teacher,
            "day": self.day,
            "time": self.time,
            "content": self.content,
            "exam": self.exam,
            "students": self.students,
            "scores": self.scores,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["course_id"],
            data["title"],
            data["capacity"],
            data["teacher"],
            data["day"],
            data["time"],
            data.get("content"),
            data.get("exam"),
            data.get("students", []),
            data.get("scores", {})
        )