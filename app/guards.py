# it parses email header strings like "Jane Doe <jane@example.com>" into 
# (display_name, email_address) tuple (("Jane Doe", "jane@example.com"))
from email.utils import parseaddr

# Defines skip_reason with three typed inputs:

# message: dict — a message object (looks like a Gmail API message dictionary, given "labelIds").
# headers: dict[str, str] — email headers mapped by name/value.
# own_address: str — the bot’s own email address.

# Return type str | None: returns a str explaining why to skip, or None if no skip condition matches.
def skip_reason(message: dict, headers:dict[str,str], own_address: str) -> str | None:
    """Return why the bot must not answer this message, or None when it may."""
    # Safely reads message["labelIds"] (defaulting to [] if missing) and checks whether "SENT" is present.
    # Prevents the bot from processing or replying to messages sent from the account.
    if "SENT" in message.get("labelIds", []):
        return "sent by us"
    # Gets headers["from"] (defaulting to ""),
    # extracts the email part ([1]) via parseaddr(...),
    # lowercases it, 
    # and compares it to own_address.lower().
    # Catches self-sent emails even if "SENT" wasn’t applied (for example, forwarded or aliased messages).
    if parseaddr(headers.get("from", ""))[1].lower() == own_address.lower():
        return "from our own address"

    # Reads the Auto-Submitted header (RFC 3834), defaulting to "no", then trims whitespace and lowercases it.
    auto_submitted = headers.get("auto-submitted","no").strip().lower()
    # Checks if the message was automatically generated/replied rather than sent manually.
    if auto_submitted != "no":
        return f"auto-submitted: {auto_submitted}"
    #Checks the Precedence header (normalized to lowercase without surrounding spaces) against a set of non-personal mail categories: "bulk", "list", or "junk".
    # Helps avoid replying to newsletters, mailing lists, and automated notifications.
    if headers.get("precedence", "").strip().lower() in {"bulk","list","junk"}:
        return "bulk or list mail"
    return None
