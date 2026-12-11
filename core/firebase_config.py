import os
import json
import firebase_admin
from firebase_admin import credentials
from tempfile import NamedTemporaryFile

def get_firebase_credentials():
    """Get Firebase credentials from environment variable or file path."""
    # First try to get credentials from environment variable
    cred_json = os.environ.get('FIREBASE_ADMIN_CREDENTIAL_JSON')
    if cred_json:
        try:
            # Parse JSON from environment variable
            cred_dict = json.loads(cred_json)
            # Create a temporary file to store the credentials
            temp = NamedTemporaryFile(delete=False)
            temp.write(json.dumps(cred_dict).encode())
            temp.close()
            return temp.name
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in FIREBASE_ADMIN_CREDENTIAL_JSON: {str(e)}")

    # If no environment variable, try to get from file path
    cred_path = os.environ.get('FIREBASE_ADMIN_CREDENTIAL_PATH')
    if cred_path:
        if not os.path.exists(cred_path):
            raise FileNotFoundError(f"Firebase credentials file not found at: {cred_path}")
        return cred_path

    raise ValueError("No Firebase credentials found. Set either FIREBASE_ADMIN_CREDENTIAL_JSON environment variable or FIREBASE_ADMIN_CREDENTIAL_PATH.")

def initialize_firebase():
    """Initialize Firebase Admin SDK with proper error handling."""
    try:
        # Try to get existing app
        return firebase_admin.get_app()
    except ValueError:
        if not (
            os.environ.get('FIREBASE_ADMIN_CREDENTIAL_JSON')
            or os.environ.get('FIREBASE_ADMIN_CREDENTIAL_PATH')
        ):
            return None

        # App doesn't exist, initialize it
        try:
            cred_path = get_firebase_credentials()
            cred = credentials.Certificate(cred_path)
            return firebase_admin.initialize_app(cred)
        except Exception as e:
            raise ValueError(f"Failed to initialize Firebase Admin SDK: {str(e)}")

# Initialize Firebase when the module is imported
firebase_app = initialize_firebase()
if firebase_app is None:
    print("Warning: Firebase credentials are not configured; Firebase features are disabled.")
