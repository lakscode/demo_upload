"""
Main application entry point for Lease File Management System.
Supports both CLI and API modes.
"""
import argparse
import sys


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(
        description='Lease File Management System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python app.py --cli       Run in command-line mode
  python app.py --api       Run as REST API server
  python app.py             Default: Run in CLI mode
        '''
    )

    parser.add_argument(
        '--cli',
        action='store_true',
        help='Run in command-line interface mode'
    )

    parser.add_argument(
        '--api',
        action='store_true',
        help='Run as REST API server'
    )

    args = parser.parse_args()

    # Default to CLI mode if no argument provided
    if not args.cli and not args.api:
        args.cli = True

    if args.cli and args.api:
        print("Error: Cannot run both CLI and API modes simultaneously.")
        print("Please choose one: --cli or --api")
        sys.exit(1)

    if args.api:
        print("Starting Lease File Management API Server...")
        from api import run_api
        run_api()
    else:
        print("Starting Lease File Management CLI...")
        from cli import run_cli
        run_cli()


if __name__ == '__main__':
    main()
