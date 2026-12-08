import json
from typing import Dict, List, Optional, Any
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class SemanticDatasetRetriever:
    """
    L6 Dense Semantic Retriever using sentence-transformers + FAISS IndexFlatIP
    with deterministic metadata post-filtering (modality, size, license).
    """

    def __init__(self, catalog_path: str, model_name: str = "all-MiniLM-L6-v2"):
        with open(catalog_path, "r", encoding="utf-8") as f:
            self.catalog: List[Dict[str, Any]] = json.load(f)

        self.id_map: Dict[str, Dict[str, Any]] = {
            item["dataset_id"]: item for item in self.catalog
        }
        self.model = SentenceTransformer(model_name)
        self.index = self._build_index()

    def _build_index(self) -> faiss.IndexFlatIP:
        documents = [
            f"{d['title']}. Domain: {d['domain']}. Modality: {d['modality']}. {d['description']}"
            for d in self.catalog
        ]
        embeddings = self.model.encode(documents, convert_to_numpy=True)
        faiss.normalize_L2(embeddings)
        dim = embeddings.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(embeddings.astype(np.float32))
        return index

    def search(
        self,
        query: str,
        modality: Optional[str] = None,
        max_size_gb: Optional[float] = None,
        license_filter: Optional[str] = None,
        top_k: int = 3,
        min_score: float = 0.20,
    ) -> List[Dict[str, Any]]:
        q_vec = self.model.encode([query], convert_to_numpy=True)
        faiss.normalize_L2(q_vec)
        scores, indices = self.index.search(q_vec.astype(np.float32), len(self.catalog))

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or score < min_score:
                continue
            item = self.catalog[idx].copy()
            item["similarity_score"] = round(float(score), 4)

            # Enforce active L5 session constraints
            if modality and item["modality"].lower() != modality.lower():
                continue
            if max_size_gb is not None and item["size_gb"] > max_size_gb:
                continue
            if license_filter and license_filter.lower() not in item["license"].lower():
                continue

            results.append(item)
            if len(results) >= top_k:
                break

        return results

    def get_by_ids(self, dataset_ids: List[str]) -> List[Dict[str, Any]]:
        return [self.id_map[did] for did in dataset_ids if did in self.id_map]