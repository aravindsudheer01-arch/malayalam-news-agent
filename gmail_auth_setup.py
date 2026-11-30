"""
gmail_auth_setup.py
-------------------
Run this once to authorize Gmail API access and create token.json.
Make sure credentials.json is in the same directory.
"""

from google_auth_oauthlib.flow import InstalledAppFlow

# The Gmail scope we need — permission to send emails
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

def main():
    # Create an OAuth flow instance using your downloaded credentials.json
    flow = InstalledAppFlow.from_client_secrets_file(
        "credentials.json", SCOPES
    )

    # Launch a local web server for user authorization
    creds = flow.run_local_server(port=0)

    # Save the credentials for the Gmail API
    with open("token.json", "w") as token:
        token.write(creds.to_json())

    print("\n✅ Gmail API token created successfully!")
    print("   You can now run:  python3 -m digest.main")

if __name__ == "__main__":
    main()
