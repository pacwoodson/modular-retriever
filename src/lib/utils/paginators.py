#import time
#import gc
import traceback
import concurrent.futures
from typing import Any, Callable, TypeAlias
from tqdm import tqdm
import os

FetchFn: TypeAlias = Callable[[int, Any | None], tuple[list[Any], Any | None]]
ProcessFn: TypeAlias = Callable[[Any], None]
BatchFn: TypeAlias = Callable[[list[Any], Callable[[int], None]], None]
CountFn: TypeAlias = Callable[[], int]

def run_parallel(fn, data_list, parallel_size=1, max_workers=None, process_batch=False, update_fn: Callable[[int], None] | None = None):
    def wrapper(item):
        try:
            result = fn(item)
            if update_fn:
                if process_batch:
                    update_fn(len(item))
                else:
                    update_fn(1)
            return result
        except Exception as e:
            item_id = item.id if hasattr(item, 'id') else item['id'] if 'id' in item else '-'
            print(f"Error processing item {item_id}: {e}")
            print(traceback.format_exc())
            raise e

    # Default to CPU count if max_workers not specified
    if max_workers is None:
        max_workers = min(32, (os.cpu_count() or 1) + 4)  # Standard formula for I/O bound tasks
        
    chunksize = len(data_list) // parallel_size

    if process_batch:
        data_list = [x for x in chunker(data_list, chunksize) if len(x) > 0]
        
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(wrapper, data_list, chunksize=chunksize))
    
    return results

def paginated_fetch(
    batch_fn: BatchFn,
    fetch_fn: FetchFn,
    batch_size = 5, 
    count_fn: CountFn | None = None,
    desc = "Paginated fetch"
):
    nb_processed = 0

    count = None
    if count_fn is not None:
        count = count_fn()
        
    cursor = None
    with tqdm(total=count, desc=desc) as pbar:
        while True:
            rows, cursor = fetch_fn(batch_size, cursor)

            if len(rows) == 0:
                break

            def update_fn(n):
                pbar.update(n)

            batch_fn(rows, update_fn)
            
            nb_processed += len(rows)

def process_paginated(
    process_fn: ProcessFn, 
    fetch_fn: FetchFn, 
    batch_size = 5, 
    parallel_size = 1, 
    count_fn: CountFn | None = None,
    desc = "Paginated fetch",
    max_workers=None,
    process_batch=False, 
    stop_on_error=False
 ):
    def batch_fn(rows, update_fn):
        if parallel_size > 1:
            try:
                run_parallel(process_fn, rows, parallel_size=parallel_size, max_workers=max_workers, process_batch=process_batch, update_fn=update_fn)
            except Exception as e:
                if stop_on_error:
                    raise e
        elif process_batch:
            try:
                process_fn(rows)
                update_fn(len(rows))
            except Exception as e:
                print(f"Error processing row in batch", rows, e)
                print(traceback.format_exc())
                if stop_on_error:
                    raise e
                else:
                    update_fn(len(rows))
        else:
            for row in rows:
                try:
                    process_fn(row)
                    update_fn(1)
                except Exception as e:
                    print(f"Error processing row", row, e)
                    print(traceback.format_exc())
                    if stop_on_error:
                        raise e
                    else:
                        update_fn(1)

    paginated_fetch(batch_fn, fetch_fn, batch_size=batch_size, count_fn=count_fn, desc=desc)

def try_stack(func):
    try:
        func()
    except Exception as e:
        print(f"An error occurred: {e}")
        print(traceback.format_exc())

def chunker(seq, size):
    return (seq[pos:pos + size] for pos in range(0, len(seq), size))