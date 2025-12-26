"""
Authentication module for user login and token management.
"""
import configparser
import hashlib
import logging
import jwt
import os
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify

from database import create_user, get_user_by_username

# Configure logging
logger = logging.getLogger(__name__)

# Load configuration
config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(__file__), 'config.ini'))

SECRET_KEY = config.get('api', 'secret_key')
TOKEN_EXPIRY_HOURS = config.getint('auth', 'token_expiry_hours')


def hash_password(password: str) -> str:
    """Hash password using SHA-256."""
    logger.debug("Entering hash_password()")
    hashed = hashlib.sha256(password.encode()).hexdigest()
    logger.debug("Exiting hash_password()")
    return hashed


def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against stored hash."""
    logger.debug("Entering verify_password()")
    result = hash_password(password) == password_hash
    logger.debug(f"Exiting verify_password() -> {result}")
    return result


def generate_token(username: str) -> str:
    """Generate JWT token for user."""
    logger.debug(f"Entering generate_token(username={username})")
    payload = {
        'username': username,
        'exp': datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS),
        'iat': datetime.utcnow()
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm='HS256')
    logger.info(f"Generated JWT token for user: {username}")
    logger.debug("Exiting generate_token()")
    return token


def decode_token(token: str) -> dict:
    """Decode and verify JWT token."""
    logger.debug("Entering decode_token()")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        logger.debug(f"Token decoded successfully for user: {payload.get('username')}")
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token decode failed: Token has expired")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Token decode failed: Invalid token - {str(e)}")
        return None


def token_required(f):
    """Decorator to require valid token for API endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        logger.debug(f"Entering token_required decorator for {f.__name__}")
        token = None

        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            if auth_header.startswith('Bearer '):
                token = auth_header.split(' ')[1]
                logger.debug("Bearer token extracted from Authorization header")

        if not token:
            logger.warning(f"Access denied to {f.__name__}: Token is missing")
            return jsonify({'error': 'Token is missing'}), 401

        payload = decode_token(token)
        if not payload:
            logger.warning(f"Access denied to {f.__name__}: Token is invalid or expired")
            return jsonify({'error': 'Token is invalid or expired'}), 401

        request.current_user = payload['username']
        logger.info(f"Token validated for user: {request.current_user}, accessing {f.__name__}")
        return f(*args, **kwargs)

    return decorated


def register_user(username: str, password: str) -> dict:
    """Register a new user."""
    logger.info(f"Entering register_user(username={username})")

    try:
        existing_user = get_user_by_username(username)
        if existing_user:
            logger.warning(f"Registration failed: Username '{username}' already exists")
            return {'success': False, 'error': 'Username already exists'}

        password_hash = hash_password(password)
        user_id = create_user(username, password_hash)

        logger.info(f"User registered successfully: {username} (ID: {user_id})")
        logger.debug("Exiting register_user()")
        return {'success': True, 'user_id': user_id, 'message': 'User registered successfully'}
    except Exception as e:
        logger.error(f"Error registering user '{username}': {str(e)}")
        return {'success': False, 'error': str(e)}


def login_user(username: str, password: str) -> dict:
    """Authenticate user and return token."""
    logger.info(f"Entering login_user(username={username})")

    try:
        user = get_user_by_username(username)

        if not user:
            logger.warning(f"Login failed: User '{username}' not found")
            return {'success': False, 'error': 'Invalid username or password'}

        if not verify_password(password, user['password_hash']):
            logger.warning(f"Login failed: Invalid password for user '{username}'")
            return {'success': False, 'error': 'Invalid username or password'}

        token = generate_token(username)
        logger.info(f"User logged in successfully: {username}")
        logger.debug("Exiting login_user()")
        return {
            'success': True,
            'token': token,
            'message': 'Login successful',
            'expires_in': f'{TOKEN_EXPIRY_HOURS} hours'
        }
    except Exception as e:
        logger.error(f"Error during login for user '{username}': {str(e)}")
        return {'success': False, 'error': str(e)}


# CLI authentication functions
def cli_login(username: str, password: str) -> tuple:
    """
    Authenticate user for CLI usage.
    Returns (success: bool, username_or_error: str)
    """
    logger.info(f"Entering cli_login(username={username})")

    try:
        user = get_user_by_username(username)

        if not user:
            logger.warning(f"CLI login failed: User '{username}' not found")
            return False, 'Invalid username or password'

        if not verify_password(password, user['password_hash']):
            logger.warning(f"CLI login failed: Invalid password for user '{username}'")
            return False, 'Invalid username or password'

        logger.info(f"CLI login successful for user: {username}")
        logger.debug("Exiting cli_login()")
        return True, username
    except Exception as e:
        logger.error(f"Error during CLI login for user '{username}': {str(e)}")
        return False, str(e)


def cli_register(username: str, password: str) -> tuple:
    """
    Register user for CLI usage.
    Returns (success: bool, message: str)
    """
    logger.info(f"Entering cli_register(username={username})")

    try:
        result = register_user(username, password)
        if result['success']:
            logger.info(f"CLI registration successful for user: {username}")
            logger.debug("Exiting cli_register()")
            return True, result['message']
        logger.warning(f"CLI registration failed for user '{username}': {result['error']}")
        return False, result['error']
    except Exception as e:
        logger.error(f"Error during CLI registration for user '{username}': {str(e)}")
        return False, str(e)
