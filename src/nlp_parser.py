import re
from typing import Dict, Any, Tuple


class InputValidatorAndParser:
    """
    L1-L3 Input Sanitizer, Intent Classifier, and Constraint Slot Extractor.
    Extracts modality, max_size_gb, license_filter, reset commands, and comparison intents.
    """

    MODALITY_KEYWORDS = {
        "image": ["image", "images", "imaging", "scan", "scans", "radiograph", "photo", "vision"],
        "tabular": ["tabular", "csv", "table", "time-series", "time series", "spreadsheet"],
        "text": ["text", "nlp", "corpus", "abstracts", "documents", "articles"],
        "audio": ["audio", "sound", "speech", "acoustic", "recordings"],
        "graph": ["graph", "molecular", "network", "molecules"],
    }

    LICENSE_PATTERNS = [
        (r"\bcc0\b", "CC0"),
        (r"\bcc-by-nc\b", "CC-BY-NC"),
        (r"\bcc-by\b", "CC-BY"),
        (r"\bopen\b|\bcommercial\b", "CC-BY"),
    ]

    # Words that carry no topic information; used to detect filter-only follow-ups
    FILLER_WORDS = {
        "only", "show", "me", "ones", "one", "those", "these", "them", "datasets", "dataset",
        "with", "a", "an", "the", "license", "licence", "licensed", "under", "below", "less",
        "than", "max", "in", "format", "please", "and", "also", "that", "are", "is", "for",
        "use", "of", "gb", "gigabytes", "gigabyte", "size", "data", "give", "get", "i", "want",
        "need", "just", "to", "be", "now", "but", "filter", "restrict", "limit", "narrow",
    }

    def _is_pure_refinement(self, lower: str) -> bool:
        """True if, after removing slot phrases and filler words, no topic words remain."""
        rest = re.sub(r"(?:under|below|less than|max|<=|<)\s*\d+(?:\.\d+)?\s*(?:gb|gigabytes?)", " ", lower)
        rest = re.sub(r"\bcc0\b|\bcc-by-nc\b|\bcc-by\b", " ", rest)
        for kws in self.MODALITY_KEYWORDS.values():
            for kw in kws:
                rest = re.sub(rf"\b{re.escape(kw)}\b", " ", rest)
        words = re.findall(r"[a-z]+", rest)
        return all(w in self.FILLER_WORDS or w in ("open", "commercial") for w in words)

    def validate_input(self, text: str) -> Tuple[bool, str]:
        if not text or not text.strip():
            return False, "Input cannot be empty. Please describe the scientific dataset you are looking for."
        cleaned = text.strip()
        if len(cleaned) > 500:
            return False, "Input exceeds 500 characters. Please provide a concise dataset search query."
        if re.fullmatch(r"[\W\d_]+", cleaned):
            return False, "Please enter meaningful text describing your research domain or dataset constraints."
        return True, cleaned

    def parse_turn(self, text: str) -> Dict[str, Any]:
        lower = text.lower()
        parsed: Dict[str, Any] = {
            "reset_filters": bool(re.search(r"\b(clear|reset|remove)\s+(all\s+)?filters?\b", lower)),
            "is_comparison": bool(re.search(r"\b(compare|comparison|difference|versus|vs)\b", lower)),
            "modality": None,
            "max_size_gb": None,
            "license_filter": None,
            "is_filter_only": False,
            "clean_query": text.strip(),
        }

        # Extract modality
        for mod, keywords in self.MODALITY_KEYWORDS.items():
            if any(re.search(rf"\b{re.escape(kw)}\b", lower) for kw in keywords):
                parsed["modality"] = mod
                break

        # Extract max size in GB (e.g., "under 15 GB", "< 10gb", "less than 5.5 GB")
        size_match = re.search(
            r"(?:under|below|less than|max|<=|<)\s*(\d+(?:\.\d+)?)\s*(?:gb|gigabytes?)",
            lower,
        )
        if size_match:
            parsed["max_size_gb"] = float(size_match.group(1))

        # Extract license
        for pattern, norm_license in self.LICENSE_PATTERNS:
            if re.search(pattern, lower):
                parsed["license_filter"] = norm_license
                break

        # Determine if user is only refining constraints on prior topic
        filter_triggers = ("only show", "filter", "restrict", "limit to", "narrow")
        # Ignore the reset clause itself ("clear filters") so it is not mistaken for a filter trigger
        lower_wo_reset = re.sub(r"\b(clear|reset|remove)\s+(all\s+)?filters?\b", " ", lower)
        has_slot = bool(parsed["modality"] or parsed["max_size_gb"] is not None or parsed["license_filter"])
        if has_slot and (
            any(t in lower_wo_reset for t in filter_triggers) or self._is_pure_refinement(lower_wo_reset)
        ):
            parsed["is_filter_only"] = True

        return parsed