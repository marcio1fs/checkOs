"""Autenticação e usuários."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, get_current_user, hash_password, verify_password, require_permission
from app.models.base import AuditLog
from app.models.user import ROLE_PERMISSIONS, RoleEnum, User
from app.schemas.user import LoginIn, TokenOut, UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


def _audit(db, user, entity, action, detail=None):
    db.add(AuditLog(user_id=user.id if user else None, entity=entity, action=action, detail=detail))


@router.post("/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.username == payload.username)).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(401, "Credenciais inválidas")
    if not user.is_active:
        raise HTTPException(403, "Usuário inativo")
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    token = create_access_token(user.id)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


# --- Usuários ---------------------------------------------------------------

@users_router.get("", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("users.view")),
):
    return db.execute(select(User).where(User.company_id == user.company_id)).scalars().all()


@users_router.post("", response_model=UserOut)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("users.create")),
):
    exists = db.execute(select(User).where(User.username == payload.username)).scalar_one_or_none()
    if exists:
        raise HTTPException(400, "Usuário já existe")
    new = User(
        company_id=user.company_id,
        name=payload.name,
        username=payload.username,
        email=payload.email,
        phone=payload.phone,
        role=payload.role,
        is_active=payload.is_active,
        password_hash=hash_password(payload.password),
    )
    db.add(new)
    _audit(db, user, "user", "create", {"username": payload.username})
    db.commit()
    db.refresh(new)
    return new


@users_router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("users.update")),
):
    target = db.get(User, user_id)
    if not target or target.company_id != user.company_id:
        raise HTTPException(404, "Usuário não encontrado")
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "password":
            if value:
                target.password_hash = hash_password(value)
        else:
            setattr(target, field, value)
    _audit(db, user, "user", "update", {"user_id": user_id})
    db.commit()
    db.refresh(target)
    return target


@users_router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("users.delete")),
):
    target = db.get(User, user_id)
    if not target or target.company_id != user.company_id:
        raise HTTPException(404, "Usuário não encontrado")
    target.is_active = False
    _audit(db, user, "user", "delete", {"user_id": user_id})
    db.commit()
    return {"message": "Usuário desativado"}


@users_router.get("/roles")
def list_roles(user: User = Depends(get_current_user)):
    return [{"role": r, "permissions": sorted(p for p in ROLE_PERMISSIONS.get(r, set()) if p != "*")}
            for r in RoleEnum]
