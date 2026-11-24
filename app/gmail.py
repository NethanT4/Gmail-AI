import base64
from email.message import EmailMessage
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from app.config import settings

SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]
PROCESSED_LABEL = "ai-processed"
ESCALATED_LABEL = "needs-human"

class Gmail:
    # self refers to specific instance of gmail being created
    def __init__(self) -> None:
        #builds oauth credentials 
        creds = Credentials(
            token = None,
            refresh_token=settings.google_refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            scopes=SCOPES,
        )

        self.service = build("gmail","v1",credentials=creds,cache_discovery=False)
        self.users = self.users.getProfile(userId="me").execute()["emailAddress"]
        # create/load aiprocessed and needshuman label ids
        self.label_ids = self._ensure_labels()

    # #makes sure the "ai-processed" and "needs-human" labels exist
    # returns a dictionary mapping each label's name to its Gmail ID
    def _ensure_labels(self) -> dict[str, str]:
        # asks for all labels on the authenticated users account
        # .get extracts the list of labels
        labels = self.users.labels().list(userId="me").execute().get("labels",[])
       # builds a {name: id} lookup dictionary
        ids = {label["name"]: label["id"] for label in labels}
        #loops over the labels 
        for name in (PROCESSED_LABEL, ESCALATED_LABEL):
            #if a label name isnt in the ids , it creates it in gmail and saves the newly generated label["id"] into ids
            if name not in ids:
                label = self.users.labels().create(userId="me", body={
                    "name":name
                }).execute()
                ids[name] = label["id"]
        return ids

    #queries your Gmail inbox for up to max_results 
    # messages that haven't been marked with ai-processed yet, 
    # and returns just their message IDs as a list of strings.
    #sets default cap of 10 messages per call
    def list_new_message_ids(self, max_results: int = 10) -> list[str]:
        response = self.users.messages().list(
            userId="me",
            #uses gmails search syntax to filter messages
            #in:inbox - messages currently in the inbox
            #excludes ai processed labels
            q=f"in:inbox -label:{PROCESSED_LABEL}",
            #tells gmail to return at most 10 matching messages in this response
            maxResults = max_results,
        ).execute() 
        return [message["id"] for message in response.get("messages", [])]

    def get_message(self, message_id: str) -> dict:
        return self.users.messages().get(
            userId="me",
            # identify the exact messages to retrieve
            id=message_id, 
            # returns complete message stucture(payload,labelids,threadid)
            format="full" 
            ).execute()

    #a thread is a full email conversation 
    # a group of related messages (the original email plus replies back and forth) grouped together by Gmail.
    def get_thread(self, thread_id: str) -> dict:
        return self.users.threads().get(
            userId="me", 
            id=thread_id, 
            format="full"
        ).execute()

    #attaches a Gmail label (such as "ai-processed" or "needs-human") 
    # to a specific email message by looking up its label ID 
    # and calling the Gmail messages().modify() endpoint.
    # message_id - id of targetted message
    # name - proccesedlabel or escalatedlabel
    def add_label(self, message_id: str, name: str) -> None:
        self.users.message().modify(
            userId="me",
            id=message_id,
            # tells gmail to add those label ids without removing existing labels
            body={
                "addLabelIds":[self.label_ids[name]]
            }
        ).execute()

    #checks whether any message inside a Gmail thread already has the "needs-human" (ESCALATED_LABEL) label applied to it
    # returning True/False
    def is_escalated(self, thread:dict) -> bool:
        #gets the internal gmail label id corresponding to needs human
        label_id = self.label_ids[ESCALATED_LABEL]
        #any - checks all messages in thread
        # iterates through each message dictionary m in thread["messages"].
        return any(label_id in m.get("labelIds", [])
                   for m in thread["messages"])

    # constructs a properly threaded email reply 
    # to a received message with your body text 
    # and sends it through the Gmail API
    def send_reply(self, message:dict, body: str) -> dict:
        headers = get_headers(message)
        subject = headers.get("subject","")
        #Build an RFC-compliant EmailMessage
        reply = EmailMessage()
        #Uses reply-to if the sender specified one, otherwise falls back to from
        reply["To"] = headers.get("reply-to") or headers["from"]
        #Keeps the existing subject if it already starts with "Re:", or prepends "Re: "
        reply["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
        #Standard email threading headers pointing to the original message's Message-ID
        reply["In-Reply-To"] = headers["message-id"]
        reply["References"] = f"{headers.get('references', '')} {headers['message-id']}".strip()
        #Sets the plain-text body of the email.
        reply.set_content(body)
        #Encode the message for Gmail
        #Gmail API expects the full raw RFC 2822 email bytes to be URL-safe base64-encoded as an ASCII string
        raw = base64.urlsafe_b64encode(reply.as_bytes()).decode()
        #Send and attach to the Gmail thread
        return self.users.messages().send(
            userId="me",
            body={
                "raw": raw,
                "threadId": message["threadId"]
                }
        ).execute()

#takes a Gmail message dictionary 
# and converts its list of header objects 
# into a clean dictionary with lowercase header names
#  as keys and their header values as values.
def get_headers(message: dict) -> dict[str, str]:
    #Gmail stores email headers like
    #(From, To, Subject, Message-ID, Reply-To, References)
    # inside message["payload"]["headers"] as a list of dictionaries, 
    # each shaped like:
    #{ "name": "Subject", "value": "Order #1042 status" }
    return {
        h["name"].lower(): h["value"] for h in
        message["payload"].get("headers", [])
    }

#extracts the plain-text body of a Gmail message by recursively searching its MIME payload for a "text/plain" part, 
# decoding its base64 content, 
# and falling back to Gmail's snippet if no plain-text body is found.
def get_body(message: dict) -> str:
    #Emails in Gmail use a tree-like MIME structure
    #find_text walks that tree depth-first
    def find_text(part: dict) -> str:
        data = part.get("body", {}).get("data")
        if part.get("mimeType") == "text/plain" and data:
            return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        for child in part.get("parts", []):
            if text := find_text(child):
                return text
        return ""

    return find_text(message["payload"]) or message.get("snippet", "")

# recursively checks a Gmail message's MIME payload tree
# to see if any part has a non-empty "filename",
# returning True if at least one attachment is found and False otherwise.
def has_attachments(message: dict) -> bool:
    #Just like get_body, a message's payload can contain nested parts
    #For any given part, walk checks two things
    #bool(part.get("filename"))
    #any(walk(p) for p in part.get("parts", []))
    def walk(part: dict) -> bool:
        return bool(part.get("filename")) or any(walk(p) for p in part.get("parts", []))
    return walk(message["payload"])

#removes quoted earlier replies from a plain-text email 
# so the AI workflow focuses on what the sender actually wrote in that message.
def strip_quoted(text: str) -> str:
    """Drop the quoted earlier messages that mail clients add below a reply."""
    lines = []
    #breaks the email body into individual lines without keeping \n characters.
    for line in text.splitlines():
        #removes "On Tue, Nov 24, 2026 at 1:00 PM Alice wrote:"
        if line.startswith("On ") and line.rstrip().endswith("wrote:"):
            break
        if not line.startswith(">"):
            lines.append(line)
    #rejoin and trim        
    return "\n".join(lines).strip()

#turns a Gmail thread dictionary into a clean, chronological plain-text 
# transcript—starting with the email subject, 
# labeling each message as "Harbor & Pine support" or "Customer", 
# and stripping quoted reply history from each message body.    
def format_thread(thread: dict, own_address: str) -> str:
    """Render a Gmail thread as plain text, oldest message first."""
    #grabs headers from the initial message in thread["messages"]
    first = get_headers(thread["messages"][0])
    #starts the transcript with the subject line.
    parts = [f"Subject: {first.get('subject', '')}"]
    for message in thread["messages"]:
        #identify the sender
        sender = get_headers(message).get("from", "")
        #assign a speaker role
        role = "Harbor & Pine support" if own_address.lower() in sender.lower() else "Customer"
        parts.append(f"{role} ({sender}):\n{strip_quoted(get_body(message))}")
    return "\n\n".join(parts)


    

