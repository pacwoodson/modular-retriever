from engines.engines import ENGINES, DEFAULT_ENGINE
from lib.engine.engine import Engine
from lib.utils.benchmark import LogTime
from lib.utils.paginators import try_stack
import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', help='Engine type to use')
    parser.add_argument('--prepare-vector', action='store_true', help='Prepare vector DB (wipe all)')
    parser.add_argument('--migrate-vector', action='store_true', help='Migrate vector DB to new format')
    parser.add_argument('--prepare-cache', action='store_true', help='Prepare transformer cache')
    parser.add_argument('--ingest', action='store_true', help='Ingest all source data into vector DB')
    parser.add_argument('--reset-errors', action='store_true', help='Reset all transformation errors')
    parser.add_argument('--evaluate', action='store_true', help='Evaluate the search configs')
    parser.add_argument('--stats', action='store_true', help='Evaluate the search configs')

    args = parser.parse_args()
  
    engine: Engine = ENGINES[args.engine] if args.engine else DEFAULT_ENGINE

    if args.prepare_vector:
        confirmation = input("Are you sure you want to prepare (wipe) the vector DB? Type 'y' to confirm: ")
        confirmation = 'y'
        if confirmation.lower() == 'y':
            engine.preparer.prepare_vector_db(wipe = True)
        else:
            print("Operation cancelled")

    if args.migrate_vector: 
        engine.preparer.prepare_vector_db(migrate = True)

    if args.prepare_cache:
        confirmation = input("Do you want to wipe the transformer cache ? Type 'y' to confirm: ")
        confirmation = 'n'
        wipe = confirmation.lower() == 'y'
        engine.preparer.prepare_cache(wipe = wipe)

    if args.ingest:
        engine.ingester.ingest_source()   

    if args.reset_errors:
        engine.preparer.reset_errors()

    if args.evaluate:
        engine.evaluator.evaluate_all_strategies(
            limit=1,
        )
        
    if args.stats:
        with LogTime('Getting stats'):
            stats = engine.transformer.cache.get_index_stats()
        print(stats)

if __name__ == "__main__":
    try_stack(main)
