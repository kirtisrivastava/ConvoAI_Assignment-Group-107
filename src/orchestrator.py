from typing import Dict, Any
from src.memory_manager import SessionMemoryManager
from src.retriever import SemanticDatasetRetriever
from src.nlp_parser import InputValidatorAndParser


class DatasetDiscoveryOrchestrator:
    """
    Core L1-L3 Dialogue Orchestrator coordinating Input Validation,
    L5 Session Memory, L6 Semantic Retrieval, and Citation-Grounded Output.
    """

    def __init__(self, catalog_path: str = "data/datasets_catalog.json", db_path: str = "session_memory.db"):
        self.memory = SessionMemoryManager(db_path=db_path)
        self.retriever = SemanticDatasetRetriever(catalog_path=catalog_path)
        self.parser = InputValidatorAndParser()

    def handle_message(self, session_id: str, user_message: str) -> Dict[str, Any]:
        is_valid, validated_or_err = self.parser.validate_input(user_message)
        if not is_valid:
            return {
                "response": f"**Input Validation Notice:** {validated_or_err}",
                "state": self.memory.get_state(session_id),
                "results": [],
            }

        state = self.memory.get_state(session_id)
        parsed = self.parser.parse_turn(validated_or_err)

        if parsed["reset_filters"]:
            state = self.memory.reset_filters(session_id)

        # Handle follow-up comparison intent using L5 memory (`last_shown_ids`)
        if parsed["is_comparison"] and state["last_shown_ids"]:
            items = self.retriever.get_by_ids(state["last_shown_ids"][:2])
            response_text = self._format_comparison(items)
            state["history"].append({"user": validated_or_err, "bot": response_text})
            self.memory.save_state(state)
            return {"response": response_text, "state": state, "results": items}

        # Update L5 session state with newly extracted slots
        if parsed["modality"]:
            state["modality"] = parsed["modality"]
        if parsed["max_size_gb"] is not None:
            state["max_size_gb"] = parsed["max_size_gb"]
        if parsed["license_filter"]:
            state["license_filter"] = parsed["license_filter"]

        # Retain prior topic if user only issued a filter refinement turn
        if not parsed["is_filter_only"] or not state["active_topic"]:
            cleaned_topic = validated_or_err
            if parsed["reset_filters"]:
                cleaned_topic = validated_or_err.split(".", 1)[-1].strip() or validated_or_err
            state["active_topic"] = cleaned_topic

        # Execute L6 semantic search + L5 constraint filtering
        results = self.retriever.search(
            query=state["active_topic"],
            modality=state["modality"],
            max_size_gb=state["max_size_gb"],
            license_filter=state["license_filter"],
            top_k=3,
        )

        # Fallback handling if constraints yield zero hits
        if not results:
            unfiltered = self.retriever.search(query=state["active_topic"], top_k=1)
            response_text = self._format_fallback(state, unfiltered)
        else:
            state["last_shown_ids"] = [r["dataset_id"] for r in results]
            response_text = self._format_results(state, results)

        state["history"].append({"user": validated_or_err, "bot": response_text})
        self.memory.save_state(state)
        return {"response": response_text, "state": state, "results": results}

    def _active_filter_banner(self, state: Dict[str, Any]) -> str:
        return (
            f"**Active Session Context (L5):** Topic=`{state['active_topic']}` | "
            f"Modality=`{state['modality'] or 'Any'}` | "
            f"Max Size=`{str(state['max_size_gb']) + ' GB' if state['max_size_gb'] is not None else 'Any'}` | "
            f"License=`{state['license_filter'] or 'Any'}`"
        )

    def _format_results(self, state: Dict[str, Any], results: list) -> str:
        lines = [self._active_filter_banner(state), "", "### Matching Scientific Datasets"]
        for idx, ds in enumerate(results, 1):
            lines.append(
                f"{idx}. **[{ds['dataset_id']}] {ds['title']}** (Similarity: `{ds['similarity_score']}`)\n"
                f"   - **Domain & Modality:** {ds['domain']} | `{ds['modality']}`\n"
                f"   - **Size & License:** `{ds['size_gb']} GB` | `{ds['license']}` "
                f"(Commercial Use: `{'Yes' if ds['commercial_use'] else 'No'}`)\n"
                f"   - **Description:** {ds['description']}\n"
                f"   - **Source:** {ds['url']}"
            )
        return "\n".join(lines)

    def _format_comparison(self, items: list) -> str:
        if len(items) < 2:
            return "At least two retrieved datasets are required in memory to compare."
        a, b = items[0], items[1]
        return (
            "### Side-by-Side Comparison (From Retained Session Memory)\n\n"
            f"| Attribute | [{a['dataset_id']}] {a['title']} | [{b['dataset_id']}] {b['title']} |\n"
            "| :--- | :--- | :--- |\n"
            f"| **Modality** | {a['modality']} | {b['modality']} |\n"
            f"| **Storage Size** | {a['size_gb']} GB | {b['size_gb']} GB |\n"
            f"| **License** | {a['license']} | {b['license']} |\n"
            f"| **Commercial Rights** | {'Permitted' if a['commercial_use'] else 'Non-Commercial Only'} | "
            f"{'Permitted' if b['commercial_use'] else 'Non-Commercial Only'} |\n"
            f"| **Record Count** | {a['records']:,} | {b['records']:,} |"
        )

    def _format_fallback(self, state: Dict[str, Any], unfiltered: list) -> str:
        msg = [
            self._active_filter_banner(state),
            "",
            "**No datasets matched all combined constraints.** Try saying `clear filters` or increasing `max_size_gb`.",
        ]
        if unfiltered:
            top = unfiltered[0]
            msg.append(
                f"\n*Closest unfiltered semantic match:* **[{top['dataset_id']}] {top['title']}** "
                f"(Modality: `{top['modality']}`, Size: `{top['size_gb']} GB`, License: `{top['license']}`)."
            )
        return "\n".join(msg)