from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from app.models.user import UserCreate, UserLogin, UserRead, Token
from app.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_current_active_user,
    get_password_hash,
)
from app.services.db import get_database


def _normalize_role(role: str) -> str:
    if not role:
        return 'user'
    r = role.strip().lower()
    mapping = {
        'giám đốc': 'ceo',
        'giám đốc (ceo)': 'ceo',
        'ceo': 'ceo',
        'nhân sự': 'hr',
        'nhan sự': 'hr',
        'hr': 'hr',
        'nhân sự (hr)': 'hr',
        'kinh doanh': 'sales',
        'sales': 'sales',
        'sale': 'sales',
        'kinh doanh (sales)': 'sales',
        'kỹ thuật': 'dev',
        'ky thuat': 'dev',
        'dev': 'dev',
        'developer': 'dev',
    }
    return mapping.get(r, r)

router = APIRouter()


@router.post('/register', response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register_user(user: UserCreate, db=Depends(get_database)):
    print(f"Registering user: {user.username}")
    existing_user = await db.users.find_one({'username': user.username})
    print(f"Existing user: {existing_user}")
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Username already registered')

    hashed_password = get_password_hash(user.password)
    normalized_role = _normalize_role(user.role)
    user_doc = {
        'username': user.username,
        'email': user.email,
        'fullname': user.fullname,
        'phone': user.phone,
        'hashed_password': hashed_password,
        'role': normalized_role,
        'isVerified': False,
        'verificationToken': '',
        'verificationExpires': None,
        'resetPasswordToken': '',
        'resetPasswordExpires': None,
        'createdAt': datetime.utcnow(),
    }
    result = await db.users.insert_one(user_doc)
    print(f"Inserted user with id: {result.inserted_id}")
    return UserRead(
        username=user.username,
        email=user.email,
        fullname=user.fullname,
        phone=user.phone,
        role=normalized_role,
        is_verified=False,
        created_at=user_doc['createdAt'],
    )


@router.post('/login', response_model=Token)
async def login_user(user: UserLogin, db=Depends(get_database)):
    db_user = await authenticate_user(db, user.username, user.password)
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Incorrect username or password',
            headers={'WWW-Authenticate': 'Bearer'},
        )

    access_token = create_access_token(
        data={'sub': db_user['username'], 'role': db_user.get('role', 'user')}
    )
    return Token(access_token=access_token, token_type='bearer', role=db_user.get('role', 'user'))


@router.get('/me', response_model=UserRead)
async def read_current_user(current_user: dict = Depends(get_current_active_user)):
    return UserRead(
        username=current_user['username'],
        email=current_user.get('email', ''),
        fullname=current_user.get('fullname', ''),
        phone=current_user.get('phone', ''),
        role=current_user.get('role', 'user'),
        is_verified=current_user.get('isVerified', False),
        created_at=current_user.get('createdAt', datetime.utcnow()),
    )
