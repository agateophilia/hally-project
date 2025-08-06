class User:
    def init(self, user_id, name, email, password, role):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.password = password
        self.role = role

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "name": self.name,
            "email": self.email,
            "password": self.password,
            "role": self.role
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["user_id"],
            data["name"],
            data["email"],
            data["password"],
            data["role"]
        )