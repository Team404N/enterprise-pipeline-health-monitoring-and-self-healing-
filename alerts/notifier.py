import logging
from config.config_loader import config

logger = logging.getLogger(__name__)

class Notifier:
    def __init__(self):
        self.enabled = config['alerts'].get('enabled', False)
        self.channels = config['alerts'].get('channels', ['console'])

    def send_alert(self, title: str, message: str, level: str = "ERROR"):
        """
        Sends an alert based on configured channels (US-023).
        """
        if not self.enabled:
            return

        for channel in self.channels:
            if channel == "console":
                if level == "ERROR":
                    logger.error(f"ALERT: {title} - {message}")
                elif level == "WARNING":
                    logger.warning(f"ALERT: {title} - {message}")
                else:
                    logger.info(f"ALERT: {title} - {message}")
            elif channel == "email":
                # Mock email sending
                logger.info(f"Sending Email Alert: {title}")
            elif channel == "slack":
                # Mock slack sending
                logger.info(f"Sending Slack Alert: {title}")
