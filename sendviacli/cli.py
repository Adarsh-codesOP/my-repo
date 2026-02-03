import argparse
import sys
import os
import requests

# Default API URL (can be overridden by environment variable)
DEFAULT_API_URL = "https://my-repo-la5t.onrender.com"
API_BASE_URL = os.environ.get("SVC_API_URL", DEFAULT_API_URL).rstrip("/")

def validate_file(file_path):
    """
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

def handle_upload(args):
    file_path = args.file_path
    validate_file(file_path)
    
    filename = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)
    
    print(f"Uploading '{filename}' ({file_size} bytes)...")
    
    try:
        # Step 1: Initialize Upload
        init_payload = {"filename": filename, "size_bytes": file_size}
        res = requests.post(f"{API_BASE_URL}/api/upload", json=init_payload)
        res.raise_for_status()
        data = res.json()
        
        upload_url = data["upload_url"]
        file_uuid = data["file_uuid"]
        
        # Step 2: Upload File Content to Storage
        with open(file_path, 'rb') as f:
            # Using simple PUT. For large files, stream upload is better.
            put_res = requests.put(upload_url, data=f, headers={"Content-Type": "application/octet-stream"})
            put_res.raise_for_status()
            
        # Step 3: Finalize
        finalize_payload = {"file_uuid": file_uuid, "filename": filename}
        fin_res = requests.post(f"{API_BASE_URL}/api/finalize", json=finalize_payload)
        fin_res.raise_for_status()
        
        code = fin_res.json()["code"]
        print(f"\nSuccess! Your code is: {code}")
        print(f"To download: svc get {code}")
        
    except requests.exceptions.HTTPError as e:
        print(f"Server Error: {e}")
        try:
            print(f"Details: {e.response.json()}")
        except:
            pass
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

def handle_get(args):
    code = args.code
    print(f"Resolving code '{code}'...")
    
    try:
        # Step 1: Resolve Code
        res = requests.get(f"{API_BASE_URL}/api/resolve/{code}")
        if res.status_code == 404:
            print("Error: Code not found or expired.")
            sys.exit(1)
        res.raise_for_status()
        
        data = res.json()
        download_url = data["download_url"]
        original_filename = data["filename"]
        
        # Determine output filename (prevent partial overwrites ideally, but MVP overwrites)
        output_path = original_filename
        if os.path.exists(output_path):
            # prompt or auto-rename? MVP: warn
            print(f"Warning: '{output_path}' already exists and will be overwritten.")
        
        print(f"Downloading '{original_filename}'...")
        
        # Step 2: Download Stream
        with requests.get(download_url, stream=True) as r:
            r.raise_for_status()
            with open(output_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192): 
                    f.write(chunk)
                    
        print(f"Saved to {os.path.abspath(output_path)}")
        
    except requests.exceptions.HTTPError as e:
        print(f"Server Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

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
