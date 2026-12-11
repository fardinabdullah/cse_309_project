from fastapi import APIRouter, Depends, HTTPException

from models.user import AccountDeletion, PasswordChange, UserCreate, UserLogin
from services.auth_service import (
    change_password,
    create_user,
    delete_account,
    get_account,
    login_user,
)
from utils.auth_dependency import get_current_user

router = APIRouter()


@router.post("/signup")
async def signup(data: UserCreate):
    user = await create_user(data)
    if user is None:
        raise HTTPException(status_code=400, detail="Email already registered")
    return {
        "message": "User created successfully",
        "user": {"user_id": user["user_id"], "name": user["name"], "email": user["email"]},
    }


@router.post("/login")
async def login(data: UserLogin):
    token = await login_user(data)
    if token is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return token


@router.get("/me")
async def get_me(current_user=Depends(get_current_user)):
    return await get_account(current_user)


@router.post("/change-password")
async def change_my_password(data: PasswordChange, current_user=Depends(get_current_user)):
    await change_password(current_user, data.current_password, data.new_password)
    return {"message": "Password changed"}


@router.post("/delete-account")
async def delete_my_account(data: AccountDeletion, current_user=Depends(get_current_user)):
    await delete_account(current_user, data.password)
    return {"message": "Your account and everything in it have been deleted"}
