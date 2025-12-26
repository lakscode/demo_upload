"""
Flask API endpoints for lease file management.
"""
import configparser
import logging
import os
from flask import Flask, request, jsonify
from flask_cors import CORS

from auth import token_required, register_user, login_user
from file_handler import (
    upload_single_file,
    process_lease_folder,
    process_all_source_folders,
    get_folder_details,
    list_all_folders,
    SOURCE_FOLDER
)
from database import initialize_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Load configuration
config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(__file__), 'config.ini'))

app = Flask(__name__)
app.config['SECRET_KEY'] = config.get('api', 'secret_key')
CORS(app)


@app.before_request
def initialize():
    """Initialize database indexes and default user on first request."""
    if not hasattr(app, '_initialized'):
        logger.info("Initializing database on first request")
        initialize_database()
        app._initialized = True
        logger.info("Database initialization completed")


@app.before_request
def log_request():
    """Log incoming requests."""
    logger.info(f"Incoming request: {request.method} {request.path} from {request.remote_addr}")


@app.after_request
def log_response(response):
    """Log outgoing responses."""
    logger.info(f"Response: {request.method} {request.path} - Status: {response.status_code}")
    return response


# Authentication endpoints
@app.route('/api/register', methods=['POST'])
def api_register():
    """Register a new user."""
    logger.info("Entering api_register()")
    data = request.get_json()

    if not data or 'username' not in data or 'password' not in data:
        logger.warning("Registration failed: Username and password required")
        return jsonify({'error': 'Username and password required'}), 400

    logger.debug(f"Attempting to register user: {data['username']}")
    result = register_user(data['username'], data['password'])

    if result['success']:
        logger.info(f"User registered successfully: {data['username']}")
        return jsonify(result), 201
    logger.warning(f"Registration failed for user '{data['username']}': {result.get('error')}")
    return jsonify(result), 400


@app.route('/api/login', methods=['POST'])
def api_login():
    """Login and get authentication token."""
    logger.info("Entering api_login()")
    data = request.get_json()

    if not data or 'username' not in data or 'password' not in data:
        logger.warning("Login failed: Username and password required")
        return jsonify({'error': 'Username and password required'}), 400

    logger.debug(f"Attempting login for user: {data['username']}")
    result = login_user(data['username'], data['password'])

    if result['success']:
        logger.info(f"User logged in successfully: {data['username']}")
        return jsonify(result), 200
    logger.warning(f"Login failed for user '{data['username']}': {result.get('error')}")
    return jsonify(result), 401


# File upload endpoints
@app.route('/api/upload/file', methods=['POST'])
@token_required
def api_upload_file():
    """
    Upload a single file.
    Requires: folder_name (form field), file (file field)
    Optional: is_main (form field, boolean)
    """
    logger.info(f"Entering api_upload_file() - User: {request.current_user}")

    if 'file' not in request.files:
        logger.error("Upload failed: No file provided")
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        logger.error("Upload failed: No file selected")
        return jsonify({'error': 'No file selected'}), 400

    folder_name = request.form.get('folder_name')
    if not folder_name:
        logger.error("Upload failed: folder_name is required")
        return jsonify({'error': 'folder_name is required'}), 400

    is_main = request.form.get('is_main', 'false').lower() == 'true'
    logger.debug(f"Uploading file: {file.filename} to folder: {folder_name}, is_main: {is_main}")

    result = upload_single_file(
        file_storage=file,
        folder_name=folder_name,
        uploaded_by=request.current_user,
        is_main=is_main
    )

    if result['success']:
        logger.info(f"File uploaded successfully: {file.filename}")
        return jsonify(result), 201
    logger.error(f"File upload failed: {result.get('error')}")
    return jsonify(result), 400


@app.route('/api/upload/folder', methods=['POST'])
@token_required
def api_upload_folder():
    """
    Process and upload a folder containing lease subfolders.
    Each subfolder is treated as one lease - the largest file is the main lease.
    Requires: folder_name (JSON body) - parent folder containing lease subfolders
    """
    logger.info(f"Entering api_upload_folder() - User: {request.current_user}")
    data = request.get_json()

    if not data or 'folder_name' not in data:
        logger.error("Folder upload failed: folder_name is required")
        return jsonify({'error': 'folder_name is required'}), 400

    folder_name = data['folder_name']
    current_directory = os.getcwd()
    parent_folder_path = os.path.join(current_directory, SOURCE_FOLDER, folder_name)

    logger.debug(f"Processing parent folder: {folder_name} at path: {parent_folder_path}")

    if not os.path.exists(parent_folder_path):
        logger.error(f"Parent folder not found: {parent_folder_path}")
        return jsonify({'error': f'Folder not found: {parent_folder_path}'}), 400

    if not os.path.isdir(parent_folder_path):
        logger.error(f"Path is not a directory: {parent_folder_path}")
        return jsonify({'error': f'Path is not a directory: {parent_folder_path}'}), 400

    # Get all subfolders (each subfolder = one lease)
    subfolders = [f for f in os.listdir(parent_folder_path)
                  if os.path.isdir(os.path.join(parent_folder_path, f))]

    logger.info(f"Found {len(subfolders)} lease subfolders in {folder_name}")

    if not subfolders:
        logger.warning(f"No subfolders found in {parent_folder_path}")
        return jsonify({'error': 'No lease subfolders found in the specified folder'}), 400

    results = {
        'success': True,
        'processed': [],
        'skipped': [],
        'errors': []
    }

    # Process each subfolder as a separate lease
    for subfolder_name in subfolders:
        subfolder_path = os.path.join(parent_folder_path, subfolder_name)
        logger.debug(f"Processing lease subfolder: {subfolder_name}")

        result = process_lease_folder(
            folder_path=subfolder_path,
            folder_name=subfolder_name,
            uploaded_by=request.current_user
        )

        if result['success']:
            results['processed'].append({
                'folder_name': subfolder_name,
                'total_files': result['total_files'],
                'main_lease': result['main_lease']
            })
            logger.info(f"Lease subfolder processed successfully: {subfolder_name}")
        elif 'already uploaded' in result.get('error', ''):
            results['skipped'].append({
                'folder_name': subfolder_name,
                'reason': 'Already uploaded'
            })
            logger.warning(f"Lease subfolder skipped (already uploaded): {subfolder_name}")
        else:
            results['errors'].append({
                'folder_name': subfolder_name,
                'error': result['error']
            })
            logger.error(f"Error processing lease subfolder '{subfolder_name}': {result['error']}")

    results['summary'] = {
        'parent_folder': folder_name,
        'total_subfolders': len(subfolders),
        'total_processed': len(results['processed']),
        'total_skipped': len(results['skipped']),
        'total_errors': len(results['errors'])
    }

    logger.info(f"Folder processing completed. Summary: {results['summary']}")
    return jsonify(results), 200


@app.route('/api/upload/all', methods=['POST'])
@token_required
def api_upload_all():
    """Process and upload all folders from source directory."""
    logger.info(f"Entering api_upload_all() - User: {request.current_user}")

    result = process_all_source_folders(uploaded_by=request.current_user)

    if result['success']:
        logger.info(f"All folders processed successfully. Summary: {result.get('summary')}")
        return jsonify(result), 200
    logger.error(f"Processing all folders failed: {result.get('error')}")
    return jsonify(result), 400


# Query endpoints
@app.route('/api/folders', methods=['GET'])
@token_required
def api_list_folders():
    """List all uploaded lease folders."""
    logger.info(f"Entering api_list_folders() - User: {request.current_user}")

    result = list_all_folders()
    logger.info(f"Listed {result.get('total_folders', 0)} folders")
    return jsonify(result), 200


@app.route('/api/folders/<folder_name>', methods=['GET'])
@token_required
def api_get_folder(folder_name):
    """Get details of a specific lease folder."""
    logger.info(f"Entering api_get_folder(folder_name={folder_name}) - User: {request.current_user}")

    result = get_folder_details(folder_name)

    if result['success']:
        logger.info(f"Retrieved folder details for: {folder_name}")
        return jsonify(result), 200
    logger.warning(f"Folder not found: {folder_name}")
    return jsonify(result), 404


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    logger.debug("Health check requested")
    return jsonify({'status': 'healthy'}), 200


def run_api():
    """Run the Flask API server."""
    host = config.get('api', 'host')
    port = config.getint('api', 'port')
    debug = config.getboolean('api', 'debug')

    logger.info(f"Starting API server on {host}:{port}")
    app.run(host=host, port=port, debug=debug)


if __name__ == '__main__':
    run_api()
