import logging
import json
import time

class StructuredLogger:
    """
    JSON Logger for structured observability.
    """
    
    def __init__(self, service_name: str):
        self.service = service_name
        self.logger = logging.getLogger(service_name)
        self.logger.setLevel(logging.INFO)
        # Prevent double logging
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(self.JSONFormatter())
            self.logger.addHandler(handler)

    class JSONFormatter(logging.Formatter):
        def format(self, record):
            log_record = {
                "timestamp": time.time(),
                "level": record.levelname,
                "message": record.getMessage(),
                "service": record.name
            }
            if hasattr(record, "extra"):
                log_record.update(record.extra)
            return json.dumps(log_record)

    def info(self, message: str, **kwargs):
        self.logger.info(message, extra={"extra": kwargs})

    def error(self, message: str, **kwargs):
        self.logger.error(message, extra={"extra": kwargs})
