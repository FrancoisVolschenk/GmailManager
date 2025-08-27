from __future__ import print_function
import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import json

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]

def load_associations() -> dict:
    with open("associations.json") as fl_in:
        associations = json.loads(fl_in.read())
    return associations

def list_messages_from_sender(sender: str, service) -> list[dict]:
    results = service.users().messages().list(userId = "me", q = f"from:{sender}").execute()
    messages = results.get("messages", [])

    if not messages:
        print(f"No emails from {sender}")
        return [dict()]
    else:
        print(f"Latest emails from {sender}: ")
        # for msg in messages:
        #     print("="*10)
        #     msg_detail = service.users().messages().get(userId = "me", id = msg["id"]).execute()
        #     # print(msg_detail)
        #     headers = msg_detail["payload"]["headers"]

        #     subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(No Subject)')
        #     print(f" - {subject}")
        #     print("="*10)
        return messages

def list_labels(service):
    results = service.users().labels().list(userId = "me").execute()
    labels = results.get("labels", [])

    if not labels:
        print("No labels found")
    else:
        print("Available Labels: ")
        for label in labels:
            print(f"- {label["name"]} (ID: {label["id"]})")
    return labels

def apply_label_to_message(message_id: str, label_id: str, service):
    service.users().messages().modify(
        userId = "me",
        id = message_id,
        body = {
            "addLabelIds": [label_id],
            "removeLabelIds": ["INBOX"]
        }
    ).execute()

def mark_as_read(message_id: str, service):
    service.users().messages().modify(
        userId = "me",
        id = message_id,
        body = {
            "addLabelIds":[],
            "removeLabelIds": ["UNREAD"]
        }
    )

def batch_apply_label_to_message(message_ids: list[str], label_id: str, service):
    service.users().messages().batchModify(
        userId = "me",
        body = {
            "ids": message_ids,
            "addLabelIds": [label_id],
            "removeLabelIds": ["INBOX"]
        }
    ).execute()

def batch_mark_as_read(message_ids: list[str], service):
    service.users().messages().batchModify(
        userId = "me",
        body = {
            "ids": message_ids,
            "addLabelIds":[],
            "removeLabelIds": ["UNREAD"]
        }
    )

def main():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port = 0)

        with open("token.json", 'w') as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials = creds)
    labels = list_labels(service)

    associations = load_associations()
    
    for target_label in associations.keys():
        label_id = ""
        for label in labels:
            if label["name"] == target_label:
                label_id = label["id"]
                break

        if label_id != "":
            for associated_sender in associations[target_label]:
                msg_ids = [msg["id"] for msg in list_messages_from_sender(associated_sender, service)]
                batch_apply_label_to_message(msg_ids, label_id, service)
                batch_mark_as_read(msg_ids, service)
        else:
            print(f"No label ID found for {target_label}")


if __name__ == '__main__':
    main()
