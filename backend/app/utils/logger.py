import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("ai_assistant")


def info(message: str) -> None:
    logger.info(message)


def error(message: str) -> None:
    logger.error(message)
