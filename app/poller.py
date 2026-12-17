#1. Imports and Logging Setup
#logging module so your script can record status updates 
# and errors with timestamps
# and severity levels.
import logging
import threading
import time

from app.config import settings
from app.gmail import Gmail
from app.pipeline import handle_message

#Configures root logging to show INFO messages, 
# formatted with timestamp (%(asctime)s), 
# log level (%(levelname)s), 
# logger name (%(name)s), 
# and message text (%(message)s).
logging.basicConfig(level=logging.INFO, 
                    format="%(asctime)s %(levelname)s %(name)s %(message)s")
#Creates a named logger called "poller" 
# so log lines clearly identify this loop as the source
logger = logging.getLogger("poller")

#2. Single Poll Cycle: poll_once()
#Defines poll_once, which runs one check-and-process cycle
#returns the number of new message
def poll_once() -> int:
    #Creates a new Gmail instance,
    #authenticating with OAuth credentials,
    #fetching the profile address, 
    # and ensuring "ai-processed" and "needs-human" labels exist.
    gmail = Gmail()
    # Queries Gmail for up to 10 inbox message IDs that do not yet have the ai-processed label.
    message_ids = gmail.list_new_message_ids()
    for message_id in message_ids:
        try:
            #Calls handle_message with the Gmail client and current message_id to process that email.
            handle_message(gmail,message_id)
        ## One bad email must not stop the loop.
        except Exception:
            logger.exception("Failed to Process %s", message_id)
    #Returns how many message IDs were fetched during this poll pass.
    return len(message_ids)

#3. Continuous Loop & Entry Point: main()
def run_loop(stop_event: threading.Event | None = None) -> None:
    """Continuously poll Gmail until stop_event is set."""
    #Logs once at startup how many seconds the poller will wait between cycles.
    logger.info("Polling every %s seconds",settings.poll_interval_seconds)
    #Starts an infinite loop
    while stop_event is None or not stop_event.is_set():
        try:
            #Runs one poll cycle and stores the number of found messages in count
            count = poll_once()
            #count is non-zero
            if count:
                #Logs how many new messages were found/handled in this cycle when at least one was present.
                logger.info("Handled %s new messages",count)
        except Exception:
            logger.exception("Poll failed")
        #Pauses execution for settings.poll_interval_seconds seconds before starting the next iteration of while True.
        if stop_event is None:
            time.sleep(settings.poll_interval_seconds)
        elif stop_event.wait(settings.poll_interval_seconds):
            break


def main() -> None:
    run_loop()

if __name__ == "__main__":
    main()


