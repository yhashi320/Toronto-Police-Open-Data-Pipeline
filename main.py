import logging 
from extract import extract 
from transform import transform
from load import load

logging.basicConfig(
    level=logging.INFO,
    format = '%(asctime)s - %(levelname)s - %(message)s'
)
def run_pipeline():
    logging.info('Pipeline started')
    logging.info('Starting extract step')
    raw_data = extract()
    logging.info("Starting transform step")
    clean_data = transform(raw_data)
    logging.info('Starting load step')
    load(clean_data)
    logging.info('Pipeline finished successfully')
if __name__ == '__main__':
    run_pipeline()
