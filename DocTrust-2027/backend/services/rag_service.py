"""RAG knowledge retrieval service for GovTrust 2027 reference rules & fraud patterns."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

KB_PATH = Path(__file__).resolve().parent.parent / "knowledge_base" / "gov_document_rules.json"

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall((text or "").lower())


class GovKnowledgeRetriever:
    """Retrieves reference validation rules and fraud patterns kept separate from user uploads."""

    def __init__(self, kb_path: Path = KB_PATH) -> None:
        self.kb_path = kb_path
        self._corpus: List[Dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if not self.kb_path.exists():
            self._corpus = []
            return
        with self.kb_path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        self._corpus = data.get("documents", [])

    def get_category_reference(self, category: str) -> Dict[str, Any]:
        """Return exact reference knowledge record for a document category if present."""
        if not self._corpus:
            self._load()
        target = (category or "").strip().lower()
        for doc in self._corpus:
            if doc.get("category", "").strip().lower() == target:
                return doc
        return {}

    def retrieve(
        self,
        *,
        category: str,
        query_text: str,
        top_k: int = 2,
    ) -> List[Dict[str, Any]]:
        """Rank reference knowledge entries via category boost + TF-IDF cosine similarity."""
        if not self._corpus:
            self._load()
        if not self._corpus:
            return []

        doc_texts: List[str] = []
        for entry in self._corpus:
            combined = " ".join(
                [
                    entry.get("category", ""),
                    entry.get("issuing_authority", ""),
                    " ".join(entry.get("mandatory_fields", [])),
                    " ".join(entry.get("format_rules", [])),
                    " ".join(entry.get("fraud_indicators", [])),
                ]
            )
            doc_texts.append(combined)

        num_docs = len(doc_texts)
        tokenized_docs = [_tokenize(txt) for txt in doc_texts]
        df: Counter[str] = Counter()
        for tokens in tokenized_docs:
            df.update(set(tokens))

        query_tokens = _tokenize(f"{category} {query_text[:1500]}")
        q_tf = Counter(query_tokens)

        scored: List[tuple[float, Dict[str, Any]]] = []
        for idx, entry in enumerate(self._corpus):
            d_tf = Counter(tokenized_docs[idx])
            dot = 0.0
            q_norm = 0.0
            d_norm = 0.0

            all_terms = set(q_tf.keys()) | set(d_tf.keys())
            for term in all_terms:
                idf = math.log((num_docs + 1) / (df.get(term, 0) + 1)) + 1.0
                qw = q_tf.get(term, 0) * idf
                dw = d_tf.get(term, 0) * idf
                dot += qw * dw
                q_norm += qw * qw
                d_norm += dw * dw

            cosine = dot / (math.sqrt(q_norm) * math.sqrt(d_norm)) if q_norm and d_norm else 0.0
            category_boost = 1.0 if entry.get("category", "").lower() == (category or "").lower() else 0.0
            total_score = round(cosine + category_boost, 4)
            scored.append((total_score, entry))

        scored.sort(key=lambda item: item[0], reverse=True)
        results: List[Dict[str, Any]] = []
        for score, entry in scored[:top_k]:
            results.append(
                {
                    "category": entry.get("category"),
                    "issuing_authority": entry.get("issuing_authority"),
                    "relevance_score": score,
                    "mandatory_fields": entry.get("mandatory_fields", []),
                    "format_rules": entry.get("format_rules", []),
                    "fraud_indicators": entry.get("fraud_indicators", []),
                    "disclaimer": entry.get("disclaimer", ""),
                }
            )
        return results


rag_retriever = GovKnowledgeRetriever()
