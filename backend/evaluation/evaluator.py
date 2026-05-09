"""
RAGAS-based evaluation for the Adaptive RAG system.
Measures: Faithfulness, Answer Relevancy, Context Recall, Context Precision.
"""

import json
from pathlib import Path
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_recall, context_precision
from backend.api.graph import run_query
from backend.core.logging import get_logger

logger = get_logger(__name__)


def run_evaluation(test_dataset_path: str, output_path: str = "data/eval_results.json") -> dict:
    """
    Run RAGAS evaluation on a test dataset.

    Test dataset format (JSON):
    [{"question": "...", "ground_truth": "...", "ground_truth_context": "..."}]
    """
    with open(test_dataset_path) as f:
        test_cases = json.load(f)

    logger.info("evaluation_started", test_cases=len(test_cases))

    questions, answers, contexts, ground_truths = [], [], [], []

    for case in test_cases:
        question = case["question"]
        result = run_query(question)

        questions.append(question)
        answers.append(result["answer"])
        contexts.append([doc for doc in result.get("source_texts", [result["answer"]])])
        ground_truths.append(case["ground_truth"])

    dataset = Dataset.from_dict({
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
    })

    scores = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_recall, context_precision],
    )

    results = {
        "faithfulness": float(scores["faithfulness"]),
        "answer_relevancy": float(scores["answer_relevancy"]),
        "context_recall": float(scores["context_recall"]),
        "context_precision": float(scores["context_precision"]),
        "num_questions": len(questions),
    }

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)

    logger.info("evaluation_complete", results=results)
    return results


def compare_routing_strategies(test_dataset_path: str) -> dict:
    """Compare adaptive routing vs always-vectorstore baseline."""
    with open(test_dataset_path) as f:
        test_cases = json.load(f)

    adaptive_scores = run_evaluation(test_dataset_path, "data/adaptive_results.json")

    # TODO: Run baseline (always vectorstore) for comparison
    # This is the quantified impact for resume bullet points
    logger.info("routing_comparison_complete", adaptive=adaptive_scores)
    return {"adaptive": adaptive_scores}
