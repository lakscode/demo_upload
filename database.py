"""
MongoDB database connection and models for lease file management.
"""
import configparser
import logging
from pymongo import MongoClient
from datetime import datetime
from bson import ObjectId
import os

# Configure logging
logger = logging.getLogger(__name__)

# Load configuration
config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(__file__), 'config.ini'))


def get_db_connection():
    """Create and return MongoDB connection."""
    logger.info("Entering get_db_connection()")
    try:
        uri = config.get('mongodb', 'uri')
        database = config.get('mongodb', 'database')
        logger.debug(f"Connecting to database: {database}")

        client = MongoClient(uri)
        logger.info(f"Successfully connected to MongoDB database: {database}")
        logger.debug("Exiting get_db_connection()")
        return client[database]
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {str(e)}")
        raise


db = get_db_connection()

# Collections
users_collection = db['users']
lease_folders_collection = db['lease_folders']
lease_files_collection = db['lease_files']
logger.debug("Database collections initialized")


def create_indexes():
    """Create necessary indexes for collections."""
    logger.info("Entering create_indexes()")
    try:
        users_collection.create_index('username', unique=True)
        logger.debug("Created unique index on users.username")

        lease_folders_collection.create_index('folder_name')
        logger.debug("Created index on lease_folders.folder_name")

        lease_files_collection.create_index('folder_id')
        logger.debug("Created index on lease_files.folder_id")

        lease_files_collection.create_index('is_main_lease')
        logger.debug("Created index on lease_files.is_main_lease")

        logger.info("Successfully created all database indexes")
        logger.debug("Exiting create_indexes()")
    except Exception as e:
        logger.error(f"Error creating indexes: {str(e)}")
        raise


def create_default_user():
    """Create default admin user if not exists."""
    logger.info("Entering create_default_user()")
    import hashlib

    try:
        default_username = config.get('auth', 'default_username')
        default_password = config.get('auth', 'default_password')

        existing_user = get_user_by_username(default_username)
        if not existing_user:
            password_hash = hashlib.sha256(default_password.encode()).hexdigest()
            create_user(default_username, password_hash)
            logger.info(f"Default user '{default_username}' created successfully")
        else:
            logger.debug(f"Default user '{default_username}' already exists")

        logger.debug("Exiting create_default_user()")
        return default_username, default_password
    except Exception as e:
        logger.error(f"Error creating default user: {str(e)}")
        raise


def initialize_database():
    """Initialize database with indexes and default user."""
    logger.info("Entering initialize_database()")
    try:
        create_indexes()
        result = create_default_user()
        logger.info("Database initialization completed successfully")
        logger.debug("Exiting initialize_database()")
        return result
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        raise


# User operations
def create_user(username: str, password_hash: str) -> str:
    """Create a new user."""
    logger.info(f"Entering create_user(username={username})")
    try:
        user = {
            'username': username,
            'password_hash': password_hash,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        result = users_collection.insert_one(user)
        user_id = str(result.inserted_id)
        logger.info(f"Successfully created user: {username} (ID: {user_id})")
        logger.debug("Exiting create_user()")
        return user_id
    except Exception as e:
        logger.error(f"Error creating user '{username}': {str(e)}")
        raise


def get_user_by_username(username: str) -> dict:
    """Get user by username."""
    logger.debug(f"Entering get_user_by_username(username={username})")
    try:
        user = users_collection.find_one({'username': username})
        if user:
            logger.debug(f"Found user: {username}")
        else:
            logger.debug(f"User not found: {username}")
        logger.debug("Exiting get_user_by_username()")
        return user
    except Exception as e:
        logger.error(f"Error getting user by username '{username}': {str(e)}")
        raise


# Lease folder operations
def create_lease_folder(folder_name: str, source_path: str, uploaded_by: str) -> str:
    """Create a new lease folder record."""
    logger.info(f"Entering create_lease_folder(folder_name={folder_name}, uploaded_by={uploaded_by})")
    try:
        folder = {
            'folder_name': folder_name,
            'source_path': source_path,
            'uploaded_by': uploaded_by,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        result = lease_folders_collection.insert_one(folder)
        folder_id = str(result.inserted_id)
        logger.info(f"Successfully created lease folder: {folder_name} (ID: {folder_id})")
        logger.debug("Exiting create_lease_folder()")
        return folder_id
    except Exception as e:
        logger.error(f"Error creating lease folder '{folder_name}': {str(e)}")
        raise


def get_lease_folder_by_name(folder_name: str) -> dict:
    """Get lease folder by name."""
    logger.debug(f"Entering get_lease_folder_by_name(folder_name={folder_name})")
    try:
        folder = lease_folders_collection.find_one({'folder_name': folder_name})
        if folder:
            logger.debug(f"Found lease folder: {folder_name}")
        else:
            logger.debug(f"Lease folder not found: {folder_name}")
        logger.debug("Exiting get_lease_folder_by_name()")
        return folder
    except Exception as e:
        logger.error(f"Error getting lease folder by name '{folder_name}': {str(e)}")
        raise


def get_all_lease_folders() -> list:
    """Get all lease folders."""
    logger.debug("Entering get_all_lease_folders()")
    try:
        folders = list(lease_folders_collection.find())
        logger.info(f"Retrieved {len(folders)} lease folders")
        logger.debug("Exiting get_all_lease_folders()")
        return folders
    except Exception as e:
        logger.error(f"Error getting all lease folders: {str(e)}")
        raise


# Lease file operations
def create_lease_file(
    folder_id: str,
    original_filename: str,
    stored_filename: str,
    stored_path: str,
    file_size: int,
    is_main_lease: bool,
    uploaded_by: str,
    document_type: str = 'other'
) -> str:
    """Create a new lease file record."""
    logger.info(f"Entering create_lease_file(original_filename={original_filename}, folder_id={folder_id}, is_main_lease={is_main_lease}, document_type={document_type})")
    try:
        file_doc = {
            'folder_id': ObjectId(folder_id),
            'original_filename': original_filename,
            'stored_filename': stored_filename,
            'stored_path': stored_path,
            'file_size': file_size,
            'is_main_lease': is_main_lease,
            'document_type': document_type,
            'uploaded_by': uploaded_by,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        }
        result = lease_files_collection.insert_one(file_doc)
        file_id = str(result.inserted_id)
        logger.info(f"Successfully created lease file: {original_filename} (ID: {file_id})")
        logger.debug("Exiting create_lease_file()")
        return file_id
    except Exception as e:
        logger.error(f"Error creating lease file '{original_filename}': {str(e)}")
        raise


def get_files_by_folder(folder_id: str) -> list:
    """Get all files in a lease folder."""
    logger.debug(f"Entering get_files_by_folder(folder_id={folder_id})")
    try:
        files = list(lease_files_collection.find({'folder_id': ObjectId(folder_id)}))
        logger.debug(f"Retrieved {len(files)} files for folder ID: {folder_id}")
        logger.debug("Exiting get_files_by_folder()")
        return files
    except Exception as e:
        logger.error(f"Error getting files for folder ID '{folder_id}': {str(e)}")
        raise


def get_main_lease_file(folder_id: str) -> dict:
    """Get the main lease file for a folder."""
    logger.debug(f"Entering get_main_lease_file(folder_id={folder_id})")
    try:
        main_file = lease_files_collection.find_one({
            'folder_id': ObjectId(folder_id),
            'is_main_lease': True
        })
        if main_file:
            logger.debug(f"Found main lease file for folder ID: {folder_id}")
        else:
            logger.debug(f"No main lease file found for folder ID: {folder_id}")
        logger.debug("Exiting get_main_lease_file()")
        return main_file
    except Exception as e:
        logger.error(f"Error getting main lease file for folder ID '{folder_id}': {str(e)}")
        raise


def get_sub_files(folder_id: str) -> list:
    """Get all sub files (amendments) for a folder."""
    logger.debug(f"Entering get_sub_files(folder_id={folder_id})")
    try:
        sub_files = list(lease_files_collection.find({
            'folder_id': ObjectId(folder_id),
            'is_main_lease': False
        }))
        logger.debug(f"Retrieved {len(sub_files)} sub files for folder ID: {folder_id}")
        logger.debug("Exiting get_sub_files()")
        return sub_files
    except Exception as e:
        logger.error(f"Error getting sub files for folder ID '{folder_id}': {str(e)}")
        raise
