from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, constr


class UserBase(BaseModel):
    username: constr(min_length=3, max_length=50)
    email: EmailStr
    fullname: constr(min_length=1, max_length=100)
    phone: constr(min_length=8, max_length=20)
    role: str = 'user'


class UserCreate(UserBase):
    password: constr(min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


class UserRead(UserBase):
    is_verified: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str
    role: str


class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = 'user'
