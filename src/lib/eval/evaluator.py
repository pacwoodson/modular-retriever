import time
from typing import Dict, List, Literal, Tuple, Union

from pydantic import BaseModel
from tqdm import tqdm

from lib.retrieve.retriever import Retriever, SearchConfig, SearchOutcome, SearchResult, SearchStrategy

class EvalExpectedResult(BaseModel):
    id: str | int
    label: Literal['E', 'S', 'C', 'I']

class EvalQuery(BaseModel):
    query: str
    expected_results: List[EvalExpectedResult]

class EvalSet(BaseModel):
    eval_queries: List[EvalQuery]

class EvalQueryResult(BaseModel):
    eval_query: EvalQuery
    search_outcome: SearchOutcome
    accuracy: float
    duration: float

class EvalStrategyResult(BaseModel):
    search_strategy: SearchStrategy
    eval_queries_results: List[EvalQueryResult]
    average_accuracy: float
    duration: float

class Evaluator:
    evaluation_set: EvalSet
    retriever: Retriever

    def __init__(self, evaluation_set: EvalSet, retriever: Retriever):
        self.evaluation_set = evaluation_set
        self.retriever = retriever

    def evaluate_all_strategies(self, filter_query = None, limit = None):
        all_tests_results: List[Tuple[str, EvalStrategyResult]] = []

        for search_strategy_name, search_strategy in self.retriever.search_strategies.items():
            eval_strategy_result = self.evaluate_strategy(search_strategy, search_strategy_name, filter_query, limit)
            all_tests_results.append((search_strategy_name, eval_strategy_result))

        sorted_results = sorted(all_tests_results, key=lambda x: x[1].average_accuracy, reverse=True)

        #print(sorted_results)

        print("All tests results sorted:")
        for name, eval_strategy_result in sorted_results:
            print(f"- {round(eval_strategy_result.average_accuracy*100, 2)}% : {name} (duration: {round(eval_strategy_result.duration, 2)}s)")

        return sorted_results

    def evaluate_strategy(self, search_strategy: SearchStrategy, test_name, filter_query = None, limit = None) -> EvalStrategyResult:
        eval_set_results: List[EvalQueryResult] = []

        eval_queries = self.evaluation_set.eval_queries
        if filter_query is not None:
            eval_queries = [eval_query for eval_query in self.evaluation_set.eval_queries if filter_query in eval_query.query]
        if limit is not None:
            eval_queries = eval_queries[:limit]

        for test_query in tqdm(eval_queries, desc=f"Testing {test_name}"):
            start_time = time.time()

            search_config = SearchConfig(
                limit=len(test_query.expected_results)+1,
                strategy=search_strategy,
            )

            search_outcome = self.retriever.search(test_query.query, search_config)
            duration = time.time() - start_time

            accuracy = self.evaluate_result(search_outcome, test_query.expected_results)

            eval_query_result = EvalQueryResult(
                eval_query=test_query,
                search_outcome=search_outcome,
                accuracy=accuracy,
                duration=duration,
            )

            eval_set_results.append(eval_query_result)

        average_accuracy = sum([x.accuracy for x in eval_set_results]) / max(len(eval_set_results), 1)
        duration = sum([x.duration for x in eval_set_results])

        return EvalStrategyResult(
            search_strategy=search_strategy,
            eval_queries_results=eval_set_results,
            average_accuracy=average_accuracy,
            duration=duration,
        )

    def evaluate_result(self, search_outcome: SearchOutcome, expected_results: List[EvalExpectedResult]):
        goods = 0
        bads = 0
        neutrals = 0

        for result in search_outcome.results:
            match = next((x for x in expected_results if x.id == result.document.id), None)
            if match:
                if match.label == 'E' or match.label == 'S':
                    goods += 1
                elif match.label == 'I':
                    bads += 1
                else:
                    neutrals += 1
            else:
                neutrals += 1


        nb_expected_good = sum([1 for x in expected_results if x.label == 'E' or x.label == 'S'])

        # TODO better metric

        return goods / nb_expected_good
