import json
from io import StringIO
from typing import Any, Dict, Optional, Tuple

from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

try:
    import numpy as np
    import pandas as pd
except ImportError:  # pragma: no cover - handled gracefully at runtime
    np = None
    pd = None


class DataAnalysisModule(BaseAssistantModule):
    def handle(self, context: AssistantContext) -> ModuleResult:
        if pd is None or np is None:
            return ModuleResult(
                intent="data_analysis",
                text="Data analysis dependencies are missing. Install pandas and numpy in the backend.",
                metadata={"module": "data_analysis", "error": "missing_dependencies"},
            )

        dataframe, error = self._load_dataframe(context.dataset)
        if error:
            return ModuleResult(
                intent="data_analysis",
                text=error,
                metadata={"module": "data_analysis", "needs_dataset": True},
            )

        summary = self._summarize_dataframe(dataframe)
        explanation = self._explain_summary_with_llm(summary, context.message)
        return ModuleResult(
            intent="data_analysis",
            text=explanation,
            metadata={"module": "data_analysis", "summary": summary},
        )

    def _load_dataframe(
        self, dataset: Optional[Dict[str, Any]]
    ) -> Tuple[Optional["pd.DataFrame"], Optional[str]]:
        if dataset is None:
            return None, "Please attach a CSV dataset so I can run analysis."

        try:
            if isinstance(dataset, str):
                frame = pd.read_csv(StringIO(dataset))
            elif isinstance(dataset, dict):
                if isinstance(dataset.get("csv"), str):
                    frame = pd.read_csv(StringIO(dataset["csv"]))
                elif isinstance(dataset.get("rows"), list):
                    frame = pd.DataFrame(dataset["rows"])
                else:
                    return None, "Unsupported dataset format. Send `dataset.csv` or `dataset.rows`."
            else:
                return None, "Unsupported dataset format."
        except Exception as exc:
            return None, f"Unable to parse dataset: {exc}"

        if frame.empty:
            return None, "The dataset is empty. Please upload a CSV with data rows."
        return frame, None

    def _summarize_dataframe(self, df: "pd.DataFrame") -> Dict[str, Any]:
        numeric_df = df.select_dtypes(include=[np.number])
        missing_counts = {column: int(value) for column, value in df.isna().sum().items()}
        sample_rows = df.head(3).to_dict(orient="records")

        numeric_summary: Dict[str, Dict[str, Optional[float]]] = {}
        if not numeric_df.empty:
            describe = numeric_df.describe().T
            for column in describe.index.tolist():
                numeric_summary[column] = {
                    "mean": self._to_float(describe.loc[column, "mean"]),
                    "median": self._to_float(numeric_df[column].median()),
                    "std": self._to_float(describe.loc[column, "std"]),
                    "min": self._to_float(describe.loc[column, "min"]),
                    "max": self._to_float(describe.loc[column, "max"]),
                }

        summary: Dict[str, Any] = {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1]),
            "column_names": [str(column) for column in df.columns.tolist()],
            "missing_values": missing_counts,
            "numeric_summary": numeric_summary,
            "sample_rows": self._normalize_records(sample_rows),
        }
        return summary

    def _explain_summary_with_llm(self, summary: Dict[str, Any], user_question: str) -> str:
        system_prompt = (
            "You are Luciter Data Analysis Assistant.\n"
            "Explain statistics clearly for non-technical users.\n"
            "Call out major trends, data quality issues, and actionable takeaways."
        )
        user_prompt = (
            f"User question: {user_question}\n\n"
            f"Computed summary JSON:\n{json.dumps(summary)}\n\n"
            "Write a concise but clear explanation with 3 sections:\n"
            "1) Snapshot\n2) Key Findings\n3) Next Steps"
        )
        context = AssistantContext(
            message=user_prompt,
            session_id="analysis-session",
            user_id="analysis-user",
            history=[],
            dataset=None,
            metadata={},
            intent="data_analysis",
        )
        try:
            return self.ask_llm(
                system_prompt=system_prompt,
                context=context,
                temperature=0.3,
                max_tokens=1000,
                include_history=False,
            )
        except RuntimeError:
            return self._fallback_explanation(summary)

    @staticmethod
    def _to_float(value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            if np.isnan(value):
                return None
        except Exception:
            pass
        try:
            return round(float(value), 6)
        except (TypeError, ValueError):
            return None

    def _normalize_records(self, rows: Any) -> Any:
        if isinstance(rows, list):
            return [self._normalize_records(item) for item in rows]
        if isinstance(rows, dict):
            return {str(key): self._normalize_records(value) for key, value in rows.items()}
        if rows is None:
            return None
        if isinstance(rows, (int, float, str, bool)):
            return rows
        return str(rows)

    @staticmethod
    def _fallback_explanation(summary: Dict[str, Any]) -> str:
        rows = summary.get("rows", 0)
        cols = summary.get("columns", 0)
        missing = summary.get("missing_values", {})
        top_missing = sorted(missing.items(), key=lambda item: item[1], reverse=True)[:3]
        top_missing_text = ", ".join(f"{name}: {count}" for name, count in top_missing)
        if not top_missing_text:
            top_missing_text = "No missing value issues were detected."

        numeric_summary = summary.get("numeric_summary", {})
        first_metric = next(iter(numeric_summary.items()), None)
        metric_text = ""
        if first_metric:
            metric_name, stats = first_metric
            metric_text = (
                f"\nExample metric `{metric_name}` has mean {stats.get('mean')} "
                f"and range {stats.get('min')} to {stats.get('max')}."
            )

        return (
            f"Snapshot: The dataset has {rows} rows and {cols} columns.\n"
            f"Key findings: Top missing-value columns are {top_missing_text}.{metric_text}\n"
            "Next steps: Clean missing values, verify outliers, then run task-specific modeling."
        )
