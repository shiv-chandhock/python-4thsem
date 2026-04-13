# ============================================================
# FILE: auth.py
# PURPOSE: Authentication & Security (Password hashing + JWT)
# DESCRIPTION: This file handles all security-related logic:
#   1. Password Hashing  - converting plain passwords to encrypted form using bcrypt
#   2. Password Verification - checking if entered password matches the stored hash
#   3. JWT Token Creation - generating a token after successful login
#   4. Token Verification - checking if a user's token is valid on each request
#
# KEY CONCEPT: Why JWT?
#   After login, the server gives the user a JWT (JSON Web Token).
#   The user sends this token with every request to prove their identity.
#   The token expires after 7 days, so the user must re-login weekly.
# ============================================================

from datetime import datetime, timedelta             # For setting token expiry time
from jose import JWTError, jwt                       # JWT library for creating/decoding tokens
import bcrypt                                        # bcrypt library for password hashing
from fastapi.security import OAuth2PasswordBearer    # FastAPI's built-in OAuth2 authentication
from fastapi import Depends, HTTPException, status   # For error handling and dependency injection
from sqlalchemy.orm import Session                   # Database session type
import os

from database import get_db                          # Our database session function
import models, schemas                               # Our models and schemas

# ============================================================
# CONFIGURATION
# ============================================================
SECRET_KEY = "super_secret_expense_tracker_key"      # Secret key used to sign JWT tokens (keep this private!)
ALGORITHM = "HS256"                                  # Hashing algorithm for JWT (HMAC with SHA-256)
ACCESS_TOKEN_EXPIRE_DAYS = 7                         # Token expires after 7 days (weekly login requirement)

# --- OAuth2 scheme ---
# This tells FastAPI where to look for the token (in the "Authorization" header)
# tokenUrl is the endpoint where users can get a token (our login endpoint)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/login")


# ============================================================
# PASSWORD FUNCTIONS
# ============================================================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Compare a plain text password with its hashed version.
    Returns True if they match, False otherwise.
    
    How it works:
    1. Convert both strings to bytes (bcrypt works with bytes, not strings)
    2. bcrypt.checkpw() internally hashes the plain password with the same salt
       and compares it with the stored hash
    """
    password_byte_enc = plain_password.encode('utf-8')          # Convert plain password to bytes
    hashed_password_byte_enc = hashed_password.encode('utf-8')  # Convert stored hash to bytes
    return bcrypt.checkpw(password_byte_enc, hashed_password_byte_enc)  # Compare them


def get_password_hash(password: str) -> str:
    """
    Hash a plain text password using bcrypt.
    Returns the hashed password as a string.
    
    How it works:
    1. Convert the password to bytes
    2. Generate a random "salt" (extra random data added before hashing)
    3. Hash the password + salt together
    4. Return the hash as a string to store in database
    """
    pwd_bytes = password.encode('utf-8')                        # Convert to bytes
    salt = bcrypt.gensalt()                                     # Generate random salt
    hashed_password = bcrypt.hashpw(password=pwd_bytes, salt=salt)  # Hash the password
    return hashed_password.decode('utf-8')                      # Convert back to string for storage


# ============================================================
# DATABASE HELPER
# ============================================================

def get_user(db: Session, username: str):
    """
    Find a user in the database by their username.
    Returns the User object if found, None otherwise.
    This is used during login and token verification.
    """
    return db.query(models.User).filter(models.User.username == username).first()


# ============================================================
# JWT TOKEN FUNCTIONS
# ============================================================

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    """
    Create a new JWT access token.
    
    Parameters:
    - data: dictionary containing user info (like {"sub": "username"})
    - expires_delta: how long until the token expires (default: 7 days)
    
    How JWT works:
    1. We take the user data and add an expiration time
    2. We encode (sign) it with our SECRET_KEY
    3. The result is a long string (the token) that the user stores
    4. When the user sends this token back, we can decode it to verify their identity
    """
    to_encode = data.copy()                                     # Copy the data (don't modify original)
    if expires_delta:
        expire = datetime.utcnow() + expires_delta              # Set custom expiry time
    else:
        expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)  # Default: 7 days
    to_encode.update({"exp": expire})                           # Add expiry to the token data
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)  # Sign and create the token
    return encoded_jwt


# ============================================================
# TOKEN VERIFICATION (runs on every protected API request)
# ============================================================

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """
    Verify the JWT token and return the current logged-in user.
    
    This function runs automatically on every protected API endpoint.
    FastAPI's Depends() system:
    1. Extracts the token from the request's "Authorization" header
    2. Calls this function to verify the token
    3. Returns the user object to the API endpoint
    
    If the token is invalid or expired, it raises a 401 Unauthorized error.
    """
    # Prepare the error response for invalid credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Step 1: Decode the JWT token using our SECRET_KEY
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # Step 2: Extract the username from the token (stored under "sub" key)
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception    # Token doesn't contain a username
        
        # Step 3: Create a TokenData object with the username
        token_data = schemas.TokenData(username=username)
        
    except JWTError:
        # Token is invalid, expired, or tampered with
        raise credentials_exception
    
    # Step 4: Look up the user in the database
    user = get_user(db, username=token_data.username)
    if user is None:
        raise credentials_exception        # User doesn't exist anymore
    
    return user                            # Return the verified user object
