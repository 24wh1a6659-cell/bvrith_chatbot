"""
RAGAS Evaluation Module for BVRIT Hyderabad AI Assistant.

This module provides evaluation metrics for the RAG system including:
- Faithfulness: Whether the answer is grounded in the provided context
- Answer Relevancy: Whether the answer addresses the question
- Context Precision: How precise the retrieved context is
- Context Recall: How much relevant information was retrieved
"""

import os
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class EvaluationResult:
    """Represents evaluation results for a RAG response."""
    faithfulness: float = 0.0
    answer_relevancy: float = 0.0
    context_precision: float = 0.0
    context_recall: float = 0.0
    
    def to_dict(self) -> dict:
        return {
            "faithfulness": round(self.faithfulness, 4),
            "answer_relevancy": round(self.answer_relevancy, 4),
            "context_precision": round(self.context_precision, 4),
            "context_recall": round(self.context_recall, 4),
        }


# =============================================================================
# FAITHFULNESS EVALUATION
# =============================================================================

def evaluate_faithfulness(answer: str, contexts: List[str]) -> float:
    """
    Evaluate if the answer is faithful to the provided context.
    
    Faithfulness measures whether the answer contains claims
    that are supported by the retrieved context.
    
    Args:
        answer: The generated answer text.
        contexts: List of context strings used for generation.
    
    Returns:
        Faithfulness score between 0.0 and 1.0.
    """
    if not contexts or not answer:
        return 0.0
    
    # Combine all contexts
    combined_context = " ".join(contexts).lower()
    
    # Split answer into sentences
    answer_sentences = [s.strip() for s in answer.replace("?", ".").replace("!", ".").split(".") if s.strip()]
    
    if not answer_sentences:
        return 0.0
    
    # Check each sentence against the context
    supported_sentences = 0
    for sentence in answer_sentences:
        # Extract key words from the sentence (skip very short sentences)
        words = [w.lower() for w in sentence.split() if len(w) > 3]
        if not words:
            supported_sentences += 1
            continue
        
        # Check if key terms from the sentence appear in the context
        matches = sum(1 for word in words if word in combined_context)
        if matches >= len(words) * 0.3:  # At least 30% of key words match
            supported_sentences += 1
    
    faithfulness = supported_sentences / max(len(answer_sentences), 1)
    return min(faithfulness, 1.0)


def evaluate_answer_relevancy(question: str, answer: str) -> float:
    """
    Evaluate if the answer is relevant to the question.
    
    Measures how well the answer addresses the question by checking
    keyword overlap and semantic relevance.
    
    Args:
        question: The original question.
        answer: The generated answer.
    
    Returns:
        Relevancy score between 0.0 and 1.0.
    """
    if not question or not answer:
        return 0.0
    
    # Extract key terms from question (nouns, important words)
    question_lower = question.lower()
    answer_lower = answer.lower()
    
    # Remove common stop words
    stop_words = {
        "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "shall", "can", "need", "dare", "ought",
        "used", "to", "of", "in", "for", "on", "with", "at", "by", "from",
        "what", "when", "where", "how", "who", "which", "why", "about",
        "tell", "me", "please", "can", "you", "i", "we", "they", "he", "she"
    }
    
    question_words = [
        w for w in question_lower.split() 
        if w not in stop_words and len(w) > 2
    ]
    
    if not question_words:
        return 0.0
    
    # Check how many question words appear in the answer
    answer_lower = answer.lower()
    matched_words = sum(1 for w in question_words if w in answer_lower)
    
    return matched_words / len(question_words)


def evaluate_context_precision(contexts: List[str], answer: str) -> float:
    """
    Evaluate how precise the retrieved context is for the answer.
    
    Measures the proportion of context that is actually relevant to the answer.
    
    Args:
        contexts: List of context strings.
        answer: The generated answer.
    
    Returns:
        Context precision score between 0.0 and 1.0.
    """
    if not contexts or not answer:
        return 0.0
    
    combined_context = " ".join(contexts).lower()
    answer_lower = answer.lower()
    
    # Extract key phrases from answer (n-grams of length 2-3)
    answer_words = answer_lower.split()
    answer_bigrams = []
    for i in range(len(answer_words) - 1):
        answer_bigrams.append(f"{answer_words[i]} {answer_words[i+1]}")
    answer_bigrams = set(answer_bigrams)
    
    if not answer_bigrams:
        return 0.0
    
    # Check how many bigrams appear in context
    matched_bigrams = sum(1 for bg in answer_bigrams if bg in combined_context)
    
    return matched_bigrams / len(answer_bigrams)


def evaluate_context_recall(contexts: List[str], question: str) -> float:
    """
    Evaluate how much of the relevant information was retrieved.
    
    Measures whether the retrieved context contains information
    needed to answer the question.
    
    Args:
        contexts: List of context strings.
        question: The original question.
    
    Returns:
        Context recall score between 0.0 and 1.0.
    """
    if not contexts or not question:
        return 0.0
    
    combined_context = " ".join(contexts).lower()
    question_lower = question.lower()
    
    # Extract key terms from question
    stop_words = {
        "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "shall", "can", "need", "dare", "used",
        "to", "of", "in", "for", "on", "with", "at", "by", "from", "up",
        "about", "into", "over", "after", "what", "when", "where", "how",
        "tell", "me", "please", "can", "you", "i", "we", "they", "he", "she"
    }
    
    question_words = [
        w for w in question_lower.split() 
        if w not in stop_words and len(w) > 2
    ]
    
    if not question_words:
        return 0.0
    
    # Check how many question words appear in the context
    combined_context = " ".join(contexts).lower()
    matched_words = sum(1 for w in question_words if w in combined_context)
    
    return matched_words / len(question_words)


# =============================================================================
# Main Evaluation Function
# =============================================================================

def evaluate_rag_response(
    question: str,
    answer: str,
    contexts: List[str]
) -> EvaluationResult:
    """
    Evaluate a RAG response across all metrics.
    
    Args:
        question: The original question.
        answer: The generated answer.
        contexts: List of retrieved context strings.
    
    Returns:
        EvaluationResult with all metric scores.
    """
    faithfulness = evaluate_faithfulness(answer, contexts)
    answer_relevancy = evaluate_answer_relevancy(question, answer)
    context_precision = evaluate_context_precision(contexts, answer)
    context_recall = evaluate_context_recall(contexts, question)
    
    return EvaluationResult(
        faithfulness=faithfulness,
        answer_relevancy=answer_relevancy,
        context_precision=context_precision,
        context_recall=context_recall,
    )


def format_evaluation_report(result: EvaluationResult) -> str:
    """
    Format evaluation results as a readable report.
    
    Args:
        result: EvaluationResult object.
    
    Returns:
        Formatted report string.
    """
    report = []
    report.append("=" * 50)
    report.append("RAGAS EVALUATION REPORT")
    report.append("=" * 50)
    report.append("")
    report.append(f"Faithfulness:       {result.faithfulness:.2%}")
    report.append(f"Answer Relevancy:   {result.answer_relevancy:.2%}")
    report.append(f"Context Precision:  {result.context_precision:.2%}")
    report.append(f"Context Recall:     {result.context_recall:.2%}")
    report.append("")
    report.append("-" * 50)
    
    # Overall assessment
    avg_score = (
        result.faithfulness
        + result.answer_relevancy
        + result.context_precision
        + result.context_recall
    ) / 4
    
    if avg_score >= 0.8:
        assessment = "Excellent - High quality RAG response"
    elif avg_score >= 0.6:
        assessment = "Good - Acceptable RAG response quality"
    elif avg_score >= 0.4:
        assessment = "Fair - Needs improvement in retrieval or generation"
    else:
        assessment = "Poor - Significant issues detected"
    
    report.append(f"\nOverall Assessment: {assessment}")
    report.append(f"Average Score: {avg_score:.2%}")
    
    return "\n".join(report)


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    """Run evaluation on sample data."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Evaluate RAG response quality")
    parser.add_argument("--question", type=str, required=True, help="The question")
    parser.add_argument("--answer", type=str, required=True, help="The generated answer")
    parser.add_argument(
        "--contexts", type=str, nargs="+", required=True,
        help="Retrieved context strings"
    )
    
    args = parser.parse_args()
    
    result = evaluate_rag_response(args.question, args.answer, args.contexts)
    print(format_evaluation_report(result))