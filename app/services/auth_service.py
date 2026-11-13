from app.core.exceptions import AppError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories import UserRepository
from app.schemas import LoginIn, SignupIn


class AuthService:
    def __init__(self, users: UserRepository):
        self.users = users

    def signup(self, data: SignupIn) -> tuple[User, str]:
        if self.users.get_by_email(data.email):
            raise AppError("Email already registered", 409, "EMAIL_EXISTS")
        user = self.users.add(User(name=data.name.strip(), email=data.email.lower(),
                                   password_hash=hash_password(data.password)))
        return user, create_access_token(user.id)

    def login(self, data: LoginIn) -> tuple[User, str]:
        user = self.users.get_by_email(data.email)
        if not user or not verify_password(data.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        return user, create_access_token(user.id)
