import hashlib
import uuid
from typing import Optional
from datetime import datetime
from pydantic import BaseModel
from sqlalchemy import select
from app.database import SessionLocal
from app.models import User

class UserRegisterInput(BaseModel):
    name: str
    email: str
    password: str
    department: Optional[str] = None

class UserLoginInput(BaseModel):
    email: str
    password: str

class UserUpdateInput(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    department: Optional[str] = None

class UserProfileResponse(BaseModel):
    id: str
    name: str
    email: str
    department: str
    created_at: str

class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = 'bearer'
    user: UserProfileResponse

class AuthService:
    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        return hashlib.sha256((password + salt).encode('utf-8')).hexdigest()

    @staticmethod
    def _response(user: User) -> UserProfileResponse:
        return UserProfileResponse(
            id=user.id, name=user.name, email=user.email,
            department=user.department,
            created_at=user.created_at.isoformat() if user.created_at else ''
        )

    def register_user(self, input_data: UserRegisterInput) -> AuthTokenResponse:
        email = input_data.email.strip().lower()
        if not email or '@' not in email:
            raise ValueError('A valid email address is required.')
        if len(input_data.password) < 6:
            raise ValueError('Password must be at least 6 characters long.')

        with SessionLocal() as db:
            if db.scalar(select(User).where(User.email == email)):
                raise ValueError('An account with this email already exists.')
            user_id = str(uuid.uuid4())
            salt = uuid.uuid4().hex
            token = f'cg_token_{uuid.uuid4().hex}'
            user = User(
                id=user_id, name=input_data.name.strip(), email=email,
                salt=salt, password_hash=self._hash_password(input_data.password, salt),
                department=(input_data.department or '').strip(),
                token=token, created_at=datetime.utcnow()
            )
            db.add(user); db.commit(); db.refresh(user)
            return AuthTokenResponse(access_token=token, user=self._response(user))

    def login_user(self, input_data: UserLoginInput) -> AuthTokenResponse:
        email = input_data.email.strip().lower()
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.email == email))
            if not user or self._hash_password(input_data.password, user.salt) != user.password_hash:
                raise ValueError('Invalid email or password.')
            user.token = f'cg_token_{uuid.uuid4().hex}'
            db.commit(); db.refresh(user)
            return AuthTokenResponse(access_token=user.token, user=self._response(user))

    def update_user(self, user_id: str, input_data: UserUpdateInput) -> UserProfileResponse:
        with SessionLocal() as db:
            user = db.get(User, user_id)
            if not user:
                raise ValueError('User account not found.')
            if input_data.name and input_data.name.strip(): user.name = input_data.name.strip()
            if input_data.email and input_data.email.strip():
                email = input_data.email.strip().lower()
                other = db.scalar(select(User).where(User.email == email, User.id != user_id))
                if other: raise ValueError('An account with this email already exists.')
                user.email = email
            if input_data.password:
                if len(input_data.password.strip()) < 6: raise ValueError('Password must be at least 6 characters long.')
                user.password_hash = self._hash_password(input_data.password.strip(), user.salt)
            if input_data.department and input_data.department.strip(): user.department = input_data.department.strip()
            db.commit(); db.refresh(user)
            return self._response(user)

    def verify_token(self, token: str) -> Optional[UserProfileResponse]:
        if not token or not token.startswith('cg_token_'): return None
        with SessionLocal() as db:
            user = db.scalar(select(User).where(User.token == token))
            return self._response(user) if user else None

auth_service = AuthService()
