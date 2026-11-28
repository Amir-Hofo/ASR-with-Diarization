from library.packages import *


class EmojiFormatter(logging.Formatter):
    EMOJI_MAP = {
        logging.DEBUG: "🐛",
        logging.INFO: "ℹ️",
        logging.WARNING: "⚠️",
        logging.ERROR: "❌",
        logging.CRITICAL: "🔥"
    }
    def format(self, record):
        record.service = getattr(record, "service", record.name)
        emoji = self.EMOJI_MAP.get(record.levelno, "")
        record.levelname = f"{emoji} {record.levelname}"
        return super().format(record)


def setup_logging(service= "app"):
    log_dir= "./logs"

    formatter= EmojiFormatter(
        fmt="%(asctime)s | %(levelname)s | %(service)s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M"
    )

    stream_handler= logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    file_handler= logging.FileHandler(
        os.path.join(log_dir, f"{service}.log"),
        encoding= "utf-8"
    )
    file_handler.setFormatter(formatter)

    logger= logging.getLogger()
    logger.setLevel(logging.INFO)
    # logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)