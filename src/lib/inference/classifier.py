from typing import List, Tuple
from transformers import pipeline

zeroshot_classifier = None

def classify(text: str, classes: List[str], hypothesis_template: str, multi_label=False) -> List[Tuple[str, float]]:
    global zeroshot_classifier
    if zeroshot_classifier is None:
        zeroshot_classifier = pipeline("zero-shot-classification", model="MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33")

    output = zeroshot_classifier(text, classes, hypothesis_template=hypothesis_template, multi_label=multi_label)
 
    scores = list(zip(output['labels'], output['scores']))
    sorted_scores = sorted(scores, key=lambda x: x[1], reverse=True)

    return sorted_scores
