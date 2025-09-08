import logging
import os

def setup_logger():
    os.makedirs('logs', exist_ok=True)
    logger = logging.getLogger('strategy_bot')
    logger.setLevel(logging.INFO)

    fmt = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    ch.setLevel(logging.INFO)
    logger.addHandler(ch)

    fh = logging.FileHandler('logs/app.log', encoding='utf-8')
    fh.setFormatter(fmt)
    fh.setLevel(logging.INFO)
    logger.addHandler(fh)

    return logger
