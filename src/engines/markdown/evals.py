from lib.eval.evaluator import EvalExpectedResult, EvalSet, EvalQuery
from engines.markdown.configs import get_markdown_source

markdown_source = get_markdown_source()

(example_cases, _) = markdown_source.fetch_many(limit=1)
example_case = example_cases[0]

evaluation_set = EvalSet(eval_queries = [   
    EvalQuery(
        query=example_case.content,
        expected_results=[
            EvalExpectedResult(id=example_case.id, label="E"),
        ]
    )
])
