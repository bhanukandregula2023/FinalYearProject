"""
Auth routes: Register and Login.
"""
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, HTTPException

from ..core.database import get_db
from ..core.security import hash_password, verify_password, create_access_token
from ..models.schemas import RegisterRequest, LoginRequest, TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register")
async def register(req: RegisterRequest):
    print("REGISTER REQUEST RECEIVED:", req.dict())
    
    if req.role == "engineer":
        if not req.organization or not req.employee_id:
            raise HTTPException(
                status_code=400,
                detail="Organization and Employee ID are required for engineer role"
            )

    db = get_db()
    existing = await db.users.find_one({"email": req.email})
    if existing:
        print("Duplicate entry attempt:", req.dict())
        raise HTTPException(status_code=400, detail="Email already registered")

    # Single Admin Enforcement
    if req.role == "admin":
        existing_admin = await db.users.find_one({"role": "admin"})
        if existing_admin:
            raise HTTPException(
                status_code=400,
                detail="Admin already exists. Multiple admin accounts are not allowed."
            )

    user_doc = {
        "full_name": req.full_name,
        "email": req.email,
        "password": hash_password(req.password),
        "role": req.role,
        "approved": req.role == "admin",  # first admin auto-approved
        "phone_number": req.phone_number or "",
        "address": req.address or "",
        "organization": req.organization or "",
        "employee_id": req.employee_id or "",
        "assigned_vehicles": [],
        "created_at": datetime.now(timezone.utc),
    }
    from pymongo.errors import DuplicateKeyError
    try:
        result = await db.users.insert_one(user_doc)
    except DuplicateKeyError:
        print("Duplicate entry attempt:", req.dict())
        raise HTTPException(status_code=400, detail="Email already registered")
        
    return {
        "message": "Registration successful. Await admin approval."
        if req.role != "admin"
        else "Admin registered and approved.",
        "user_id": str(result.inserted_id),
    }


@router.post("/login", response_model=TokenResponse)
async def login(req: LoginRequest):
    import re
    email = req.email.strip() if req.email else ""
    password = req.password

    if not email:
        raise HTTPException(status_code=400, detail="Email is required")
    if not re.match(r'^[a-zA-Z0-9_.+-]+@gmail\.com$', email):
        raise HTTPException(status_code=400, detail="Invalid Gmail address")
        
    if not password:
        raise HTTPException(status_code=400, detail="Password is required")
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters and include letters and numbers")

    db = get_db()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not user.get("approved"):
        raise HTTPException(status_code=403, detail="Account not yet approved by admin")

    token = create_access_token(
        data={"sub": str(user["_id"]), "role": user["role"]}
    )
    return TokenResponse(
        access_token=token,
        role=user["role"],
        full_name=user["full_name"],
    )


@router.get("/admin-exists")
async def check_admin_exists():
    db = get_db()
    admin = await db.users.find_one({"role": "admin"})
    return {"exists": admin is not None}
