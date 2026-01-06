"""
File handling module for uploading and managing lease files.
"""
import configparser
import logging
import os
import shutil
import uuid
from datetime import datetime

# Configure logging
logger = logging.getLogger(__name__)

from database import (
    create_lease_folder,
    create_lease_file,
    get_lease_folder_by_name,
    get_all_lease_folders,
    get_files_by_folder,
    get_main_lease_file,
    get_sub_files
)

# Load configuration
config = configparser.ConfigParser()
config.read(os.path.join(os.path.dirname(__file__), 'config.ini'))

UPLOAD_FOLDER = os.path.join(
    os.path.dirname(__file__),
    config.get('storage', 'upload_folder')
)
SOURCE_FOLDER = config.get('storage', 'source_folder')


def ensure_upload_folder():
    """Ensure the upload folder exists."""
    logger.debug("Entering ensure_upload_folder()")
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
        logger.info(f"Created upload folder: {UPLOAD_FOLDER}")
    logger.debug("Exiting ensure_upload_folder()")


def get_file_size(file_path: str) -> int:
    """Get file size in bytes."""
    logger.debug(f"Entering get_file_size(file_path={file_path})")
    size = os.path.getsize(file_path)
    logger.debug(f"Exiting get_file_size() -> {size} bytes")
    return size


def generate_stored_filename(original_filename: str) -> str:
    """Generate unique filename for storage."""
    logger.debug(f"Entering generate_stored_filename(original_filename={original_filename})")
    ext = os.path.splitext(original_filename)[1]
    unique_id = uuid.uuid4().hex[:8]
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    stored_filename = f"{timestamp}_{unique_id}{ext}"
    logger.debug(f"Exiting generate_stored_filename() -> {stored_filename}")
    return stored_filename


def detect_document_type(filename: str) -> str:
    """
    Detect document type from filename.
    Returns: 'amendment', 'letter', or 'other'
    """
    logger.debug(f"Entering detect_document_type(filename={filename})")
    filename_lower = filename.lower()

    # Check for amendment keywords
    amendment_keywords = ['amendment', 'amend', 'addendum', 'modification', 'extension', 'renewal']
    for keyword in amendment_keywords:
        if keyword in filename_lower:
            logger.debug(f"Detected document type: amendment (keyword: {keyword})")
            return 'amendment'

    # Check for letter keywords
    letter_keywords = ['letter', 'correspondence', 'notice', 'memo', 'memorandum', 'consent', 'estoppel', 'snda', 'subordination']
    for keyword in letter_keywords:
        if keyword in filename_lower:
            logger.debug(f"Detected document type: letter (keyword: {keyword})")
            return 'letter'

    logger.debug("Detected document type: other")
    return 'other'


def copy_file_to_storage(source_path: str, folder_name: str, stored_filename: str) -> str:
    """
    Copy file from source to upload folder.
    Returns the stored path.
    """
    logger.debug(f"Entering copy_file_to_storage(source_path={source_path}, folder_name={folder_name}, stored_filename={stored_filename})")
    try:
        ensure_upload_folder()

        # Create folder-specific directory in upload folder
        folder_path = os.path.join(UPLOAD_FOLDER, folder_name)
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
            logger.info(f"Created folder directory: {folder_path}")

        destination_path = os.path.join(folder_path, stored_filename)
        shutil.copy2(source_path, destination_path)
        logger.info(f"Successfully copied file from {source_path} to {destination_path}")
        logger.debug(f"Exiting copy_file_to_storage() -> {destination_path}")
        return destination_path
    except Exception as e:
        logger.error(f"Error copying file to storage: {str(e)}")
        raise


def process_lease_folder(folder_path: str, folder_name: str, uploaded_by: str) -> dict:
    """
    Process a lease folder - identify main lease and sub files,
    copy to storage, and save to database.

    The largest file is considered the main lease.
    """
    logger.info(f"Entering process_lease_folder(folder_path={folder_path}, folder_name={folder_name}, uploaded_by={uploaded_by})")

    try:
        if not os.path.exists(folder_path):
            logger.error(f"Folder not found: {folder_path}")
            return {'success': False, 'error': f'Folder not found: {folder_path}'}

        # Check if folder already processed
        existing_folder = get_lease_folder_by_name(folder_name)
        if existing_folder:
            logger.warning(f"Folder already uploaded: {folder_name}")
            return {'success': False, 'error': f'Folder already uploaded: {folder_name}'}

        # Get all files in the folder
        files = []
        for filename in os.listdir(folder_path):
            file_path = os.path.join(folder_path, filename)
            if os.path.isfile(file_path):
                files.append({
                    'filename': filename,
                    'path': file_path,
                    'size': get_file_size(file_path)
                })
        logger.debug(f"Found {len(files)} files in folder")

        if not files:
            logger.error(f"No files found in folder: {folder_path}")
            return {'success': False, 'error': 'No files found in folder'}

        # Find the largest file (main lease)
        files.sort(key=lambda x: x['size'], reverse=True)
        main_lease_filename = files[0]['filename']
        logger.info(f"Identified main lease file: {main_lease_filename}")

        # Create folder record in database
        folder_id = create_lease_folder(folder_name, folder_path, uploaded_by)
        logger.info(f"Created folder record in database with ID: {folder_id}")

        processed_files = []

        for file_info in files:
            is_main = file_info['filename'] == main_lease_filename
            stored_filename = generate_stored_filename(file_info['filename'])
            document_type = 'main_lease' if is_main else detect_document_type(file_info['filename'])

            # Copy file to storage
            stored_path = copy_file_to_storage(
                file_info['path'],
                folder_name,
                stored_filename
            )

            # Save file record to database
            file_id = create_lease_file(
                folder_id=folder_id,
                original_filename=file_info['filename'],
                stored_filename=stored_filename,
                stored_path=stored_path,
                file_size=file_info['size'],
                is_main_lease=is_main,
                uploaded_by=uploaded_by,
                document_type=document_type
            )
            logger.info(f"Saved file record to database: {file_info['filename']} (ID: {file_id}, is_main: {is_main}, document_type: {document_type})")

            processed_files.append({
                'file_id': file_id,
                'original_filename': file_info['filename'],
                'stored_filename': stored_filename,
                'size': file_info['size'],
                'is_main_lease': is_main,
                'document_type': document_type
            })

        logger.info(f"Successfully processed folder '{folder_name}' with {len(processed_files)} files")
        logger.debug("Exiting process_lease_folder()")
        return {
            'success': True,
            'folder_id': folder_id,
            'folder_name': folder_name,
            'total_files': len(processed_files),
            'main_lease': main_lease_filename,
            'files': processed_files
        }
    except Exception as e:
        logger.error(f"Error processing lease folder '{folder_name}': {str(e)}")
        return {'success': False, 'error': str(e)}


def process_all_source_folders(uploaded_by: str) -> dict:
    """
    Process all folders from the source directory.
    """
    logger.info(f"Entering process_all_source_folders(uploaded_by={uploaded_by})")

    try:
        if not os.path.exists(SOURCE_FOLDER):
            logger.error(f"Source folder not found: {SOURCE_FOLDER}")
            return {'success': False, 'error': f'Source folder not found: {SOURCE_FOLDER}'}

        results = {
            'success': True,
            'processed': [],
            'skipped': [],
            'errors': []
        }

        folder_names = os.listdir(SOURCE_FOLDER)
        logger.info(f"Found {len(folder_names)} items in source folder")

        for folder_name in folder_names:
            folder_path = os.path.join(SOURCE_FOLDER, folder_name)

            if os.path.isdir(folder_path):
                logger.debug(f"Processing folder: {folder_name}")
                result = process_lease_folder(folder_path, folder_name, uploaded_by)

                if result['success']:
                    results['processed'].append({
                        'folder_name': folder_name,
                        'total_files': result['total_files'],
                        'main_lease': result['main_lease']
                    })
                    logger.info(f"Successfully processed folder: {folder_name}")
                elif 'already uploaded' in result.get('error', ''):
                    results['skipped'].append({
                        'folder_name': folder_name,
                        'reason': 'Already uploaded'
                    })
                    logger.warning(f"Skipped folder (already uploaded): {folder_name}")
                else:
                    results['errors'].append({
                        'folder_name': folder_name,
                        'error': result['error']
                    })
                    logger.error(f"Error processing folder '{folder_name}': {result['error']}")

        results['summary'] = {
            'total_processed': len(results['processed']),
            'total_skipped': len(results['skipped']),
            'total_errors': len(results['errors'])
        }

        logger.info(f"Completed processing all folders. Processed: {results['summary']['total_processed']}, Skipped: {results['summary']['total_skipped']}, Errors: {results['summary']['total_errors']}")
        logger.debug("Exiting process_all_source_folders()")
        return results
    except Exception as e:
        logger.error(f"Error processing all source folders: {str(e)}")
        return {'success': False, 'error': str(e)}


def upload_single_file(file_storage, folder_name: str, uploaded_by: str, is_main: bool = False) -> dict:
    """
    Upload a single file via API.
    file_storage: Flask FileStorage object
    """
    logger.info(f"Entering upload_single_file(folder_name={folder_name}, uploaded_by={uploaded_by}, is_main={is_main})")

    try:
        ensure_upload_folder()

        # Get or create folder record
        folder = get_lease_folder_by_name(folder_name)
        if not folder:
            folder_id = create_lease_folder(folder_name, '', uploaded_by)
            logger.info(f"Created new folder record: {folder_name} (ID: {folder_id})")
        else:
            folder_id = str(folder['_id'])
            logger.debug(f"Using existing folder: {folder_name} (ID: {folder_id})")

        original_filename = file_storage.filename
        stored_filename = generate_stored_filename(original_filename)
        logger.debug(f"Original filename: {original_filename}, Stored filename: {stored_filename}")

        # Create folder-specific directory
        folder_path = os.path.join(UPLOAD_FOLDER, folder_name)
        if not os.path.exists(folder_path):
            os.makedirs(folder_path)
            logger.info(f"Created folder directory: {folder_path}")

        stored_path = os.path.join(folder_path, stored_filename)

        # Save file
        file_storage.save(stored_path)
        file_size = get_file_size(stored_path)
        logger.info(f"Saved file to: {stored_path} (size: {file_size} bytes)")

        # Save to database
        file_id = create_lease_file(
            folder_id=folder_id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            stored_path=stored_path,
            file_size=file_size,
            is_main_lease=is_main,
            uploaded_by=uploaded_by
        )
        logger.info(f"Successfully uploaded file: {original_filename} (ID: {file_id})")
        logger.debug("Exiting upload_single_file()")

        return {
            'success': True,
            'file_id': file_id,
            'original_filename': original_filename,
            'stored_filename': stored_filename,
            'size': file_size,
            'is_main_lease': is_main
        }
    except Exception as e:
        logger.error(f"Error uploading file: {str(e)}")
        return {'success': False, 'error': str(e)}


def get_folder_details(folder_name: str) -> dict:
    """Get details of a lease folder including all files."""
    logger.info(f"Entering get_folder_details(folder_name={folder_name})")

    try:
        folder = get_lease_folder_by_name(folder_name)
        if not folder:
            logger.warning(f"Folder not found: {folder_name}")
            return {'success': False, 'error': 'Folder not found'}

        folder_id = str(folder['_id'])
        files = get_files_by_folder(folder_id)

        main_lease = get_main_lease_file(folder_id)
        sub_files = get_sub_files(folder_id)

        logger.info(f"Successfully retrieved folder details: {folder_name} (total files: {len(files)})")
        logger.debug("Exiting get_folder_details()")

        # Categorize sub_files by document_type
        amendments = [f for f in sub_files if f.get('document_type') == 'amendment']
        letters = [f for f in sub_files if f.get('document_type') == 'letter']
        other_files = [f for f in sub_files if f.get('document_type', 'other') not in ['amendment', 'letter']]

        return {
            'success': True,
            'folder_id': folder_id,
            'folder_name': folder['folder_name'],
            'source_path': folder['source_path'],
            'uploaded_by': folder['uploaded_by'],
            'created_at': folder['created_at'].isoformat(),
            'main_lease': {
                'filename': main_lease['original_filename'],
                'size': main_lease['file_size'],
                'stored_path': main_lease['stored_path']
            } if main_lease else None,
            'amendments': [{
                'filename': f['original_filename'],
                'size': f['file_size'],
                'stored_path': f['stored_path'],
                'document_type': 'amendment'
            } for f in amendments],
            'letters': [{
                'filename': f['original_filename'],
                'size': f['file_size'],
                'stored_path': f['stored_path'],
                'document_type': 'letter'
            } for f in letters],
            'other_documents': [{
                'filename': f['original_filename'],
                'size': f['file_size'],
                'stored_path': f['stored_path'],
                'document_type': f.get('document_type', 'other')
            } for f in other_files],
            'sub_files': [{
                'filename': f['original_filename'],
                'size': f['file_size'],
                'stored_path': f['stored_path'],
                'document_type': f.get('document_type', 'other')
            } for f in sub_files],
            'total_files': len(files)
        }
    except Exception as e:
        logger.error(f"Error getting folder details for '{folder_name}': {str(e)}")
        return {'success': False, 'error': str(e)}


def list_all_folders() -> dict:
    """List all uploaded lease folders."""
    logger.info("Entering list_all_folders()")

    try:
        folders = get_all_lease_folders()
        logger.debug(f"Retrieved {len(folders)} folders from database")

        folder_list = []
        for folder in folders:
            folder_id = str(folder['_id'])
            files = get_files_by_folder(folder_id)
            main_lease = get_main_lease_file(folder_id)

            # Determine source category based on source_path
            source_path = folder.get('source_path', '')
            if 'input_files_new' in source_path:
                source_category = 'new'
            elif 'input_files' in source_path:
                source_category = 'old'
            else:
                source_category = 'unknown'

            folder_list.append({
                'folder_id': folder_id,
                'folder_name': folder['folder_name'],
                'total_files': len(files),
                'main_lease': main_lease['original_filename'] if main_lease else None,
                'uploaded_by': folder['uploaded_by'],
                'created_at': folder['created_at'].isoformat(),
                'source_path': source_path,
                'source_category': source_category
            })

        logger.info(f"Successfully listed {len(folder_list)} folders")
        logger.debug("Exiting list_all_folders()")

        return {
            'success': True,
            'total_folders': len(folder_list),
            'folders': folder_list
        }
    except Exception as e:
        logger.error(f"Error listing folders: {str(e)}")
        return {'success': False, 'error': str(e)}
