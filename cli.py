"""
Command-line interface for lease file management.
"""
import getpass
import sys

from auth import cli_login, cli_register
from file_handler import (
    process_all_source_folders,
    process_lease_folder,
    list_all_folders,
    get_folder_details,
    SOURCE_FOLDER
)
from database import initialize_database
import os


def print_header():
    """Print application header."""
    print("\n" + "=" * 60)
    print("       LEASE FILE MANAGEMENT SYSTEM")
    print("=" * 60)


def print_menu():
    """Print main menu options."""
    print("\n--- Main Menu ---")
    print("1. Upload all folders from source")
    print("2. Upload specific folder")
    print("3. List all uploaded folders")
    print("4. View folder details")
    print("5. Exit")
    print("-" * 30)


def get_credentials():
    """Get username and password from user."""
    username = input("Username: ").strip()
    password = getpass.getpass("Password: ")
    return username, password


def authenticate_user() -> str:
    """
    Authenticate user for CLI session.
    Returns username if successful, exits otherwise.
    """
    print("\n--- Authentication Required ---")
    print("1. Login")
    print("2. Register new user")

    choice = input("Enter choice (1/2): ").strip()

    username, password = get_credentials()

    if choice == '2':
        success, message = cli_register(username, password)
        if success:
            print(f"[OK] {message}")
            print("Please login with your new credentials.")
            username, password = get_credentials()
        else:
            print(f"[ERROR] {message}")
            sys.exit(1)

    success, result = cli_login(username, password)
    if success:
        print(f"[OK] Logged in as: {result}")
        return result
    else:
        print(f"[ERROR] {result}")
        sys.exit(1)


def upload_all_folders(username: str):
    """Upload all folders from source directory."""
    print(f"\nSource folder: {SOURCE_FOLDER}")
    confirm = input("Proceed with uploading all folders? (y/n): ").strip().lower()

    if confirm != 'y':
        print("Operation cancelled.")
        return

    print("\nProcessing folders...")
    result = process_all_source_folders(uploaded_by=username)

    if result['success']:
        summary = result['summary']
        print(f"\n[SUMMARY]")
        print(f"  Processed: {summary['total_processed']} folders")
        print(f"  Skipped: {summary['total_skipped']} folders")
        print(f"  Errors: {summary['total_errors']} folders")

        if result['processed']:
            print("\n[PROCESSED FOLDERS]")
            for folder in result['processed']:
                print(f"  - {folder['folder_name']}: {folder['total_files']} files")
                print(f"    Main lease: {folder['main_lease']}")

        if result['skipped']:
            print("\n[SKIPPED FOLDERS]")
            for folder in result['skipped']:
                print(f"  - {folder['folder_name']}: {folder['reason']}")

        if result['errors']:
            print("\n[ERRORS]")
            for folder in result['errors']:
                print(f"  - {folder['folder_name']}: {folder['error']}")
    else:
        print(f"[ERROR] {result['error']}")


def upload_specific_folder(username: str):
    """Upload a specific folder."""
    folder_name = input("Enter folder name: ").strip()

    if not folder_name:
        print("[ERROR] Folder name is required.")
        return

    folder_path = os.path.join(SOURCE_FOLDER, folder_name)

    print(f"\nProcessing folder: {folder_path}")
    result = process_lease_folder(
        folder_path=folder_path,
        folder_name=folder_name,
        uploaded_by=username
    )

    if result['success']:
        print(f"\n[OK] Folder uploaded successfully!")
        print(f"  Folder ID: {result['folder_id']}")
        print(f"  Total files: {result['total_files']}")
        print(f"  Main lease: {result['main_lease']}")
        print("\n[FILES]")
        for f in result['files']:
            file_type = "MAIN" if f['is_main_lease'] else "SUB"
            print(f"  [{file_type}] {f['original_filename']} ({f['size']} bytes)")
    else:
        print(f"[ERROR] {result['error']}")


def list_folders():
    """List all uploaded folders."""
    result = list_all_folders()

    if result['success']:
        print(f"\n[UPLOADED FOLDERS] Total: {result['total_folders']}")
        print("-" * 60)

        if not result['folders']:
            print("No folders uploaded yet.")
            return

        for folder in result['folders']:
            print(f"\nFolder: {folder['folder_name']}")
            print(f"  ID: {folder['folder_id']}")
            print(f"  Files: {folder['total_files']}")
            print(f"  Main Lease: {folder['main_lease']}")
            print(f"  Uploaded by: {folder['uploaded_by']}")
            print(f"  Date: {folder['created_at']}")
    else:
        print(f"[ERROR] {result.get('error', 'Unknown error')}")


def view_folder_details():
    """View details of a specific folder."""
    folder_name = input("Enter folder name: ").strip()

    if not folder_name:
        print("[ERROR] Folder name is required.")
        return

    result = get_folder_details(folder_name)

    if result['success']:
        print(f"\n[FOLDER DETAILS]")
        print(f"  Name: {result['folder_name']}")
        print(f"  ID: {result['folder_id']}")
        print(f"  Source: {result['source_path']}")
        print(f"  Uploaded by: {result['uploaded_by']}")
        print(f"  Date: {result['created_at']}")
        print(f"  Total files: {result['total_files']}")

        if result['main_lease']:
            print(f"\n[MAIN LEASE]")
            ml = result['main_lease']
            print(f"  Filename: {ml['filename']}")
            print(f"  Size: {ml['size']} bytes")
            print(f"  Path: {ml['stored_path']}")

        if result['sub_files']:
            print(f"\n[SUB FILES / AMENDMENTS]")
            for sf in result['sub_files']:
                print(f"  - {sf['filename']} ({sf['size']} bytes)")
    else:
        print(f"[ERROR] {result['error']}")


def run_cli():
    """Run the command-line interface."""
    print_header()

    # Initialize database with indexes and default user
    default_user, default_pass = initialize_database()
    print(f"\nDefault credentials - Username: {default_user}, Password: {default_pass}")

    # Authenticate user
    username = authenticate_user()

    while True:
        print_menu()
        choice = input("Enter choice (1-5): ").strip()

        if choice == '1':
            upload_all_folders(username)
        elif choice == '2':
            upload_specific_folder(username)
        elif choice == '3':
            list_folders()
        elif choice == '4':
            view_folder_details()
        elif choice == '5':
            print("\nGoodbye!")
            break
        else:
            print("[ERROR] Invalid choice. Please try again.")


if __name__ == '__main__':
    run_cli()
