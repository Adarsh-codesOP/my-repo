import argparse
import sys
import os
import requests

# Configuration (In a real app, this might come from env vars or config file)
API_BASE_URL = "https://api.sendvia.cli/v1" # Placeholder

def validate_file(file_path):
    """
    Step 6: Local Validation Strategy
    Validates file existence, type, and permissions before network operations.
    """
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' does not exist.")
        sys.exit(1)
    
    if os.path.isdir(file_path):
        print(f"Error: '{file_path}' is a directory. Only single files are supported.")
        sys.exit(1)
        
    if not os.access(file_path, os.R_OK):
        print(f"Error: Permission denied reading '{file_path}'.")
        sys.exit(1)
        
    # Optional: Size check (e.g., 1GB limit)
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > 1024:
        print(f"Error: File is too large ({size_mb:.2f}MB). Limit is 1GB.")
        sys.exit(1)

def handle_upload(args):
    """
    Step 8: Upload Endpoint Design (Client Side)
    """
    file_path = args.file_path
    validate_file(file_path)
    
    print(f"Read to upload: {file_path}")
    print("Contacting server...")
    
    # Mocking the interaction for now
    # 1. Get Pre-signed URL
    # response = requests.post(f"{API_BASE_URL}/upload", json={"filename": os.path.basename(file_path)})
    # ...
    
    print(" Simon says: Upload feature not connected to live backend yet.")
    print(" [MOCK] Upload successful. usage code: 8X2A")

def handle_get(args):
    """
    Step 9: Download Endpoint Design (Client Side)
    """
    code = args.code
    print(f"Looking up code: {code}")
    print("Contacting server...")
    
    # Mocking the interaction
    # response = requests.get(f"{API_BASE_URL}/resolve/{code}")
    # ...
    
    print(" Simon says: Download feature not connected to live backend yet.")
    print(" [MOCK] File 'document.pdf' downloaded to current directory.")

def main():
    parser = argparse.ArgumentParser(
        description="sendviacli (svc) - Secure, fast, single-file sharing."
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Upload Command
    upload_parser = subparsers.add_parser("upload", help="Upload a file and get a short code")
    upload_parser.add_argument("file_path", help="Path to the file to upload")
    
    # Get Command
    get_parser = subparsers.add_parser("get", help="Retrieve a file using a code")
    get_parser.add_argument("code", help="The short code for the file")
    
    args = parser.parse_args()
    
    if args.command == "upload":
        handle_upload(args)
    elif args.command == "get":
        handle_get(args)
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    main()
