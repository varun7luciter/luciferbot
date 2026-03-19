import base64
import json
from io import BytesIO, StringIO
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

from ..types import AssistantContext, ModuleResult
from .base import BaseAssistantModule

if TYPE_CHECKING:
    import numpy as np
    import pandas as pd

try:
    import numpy as np
    import pandas as pd
except ImportError:  # pragma: no cover - handled gracefully at runtime
    np = None
    pd = None


TEXT_TABLE_EXTENSIONS = {"", ".csv", ".tsv", ".txt", ".dat", ".log"}
JSON_EXTENSIONS = {".json", ".jsonl", ".ndjson"}
EXCEL_EXTENSIONS = {".xlsx", ".xlsm", ".xls", ".ods"}
PARQUET_EXTENSIONS = {".parquet"}
MIME_EXTENSION_HINTS = {
    "text/csv": ".csv",
    "text/plain": ".txt",
    "text/tab-separated-values": ".tsv",
    "application/json": ".json",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.oasis.opendocument.spreadsheet": ".ods",
    "application/parquet": ".parquet",
    "application/x-parquet": ".parquet",
}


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
            return None, "Please attach a dataset file so I can run analysis."

        try:
            frame = self._deserialize_dataset(dataset)
        except ValueError as exc:
            return None, str(exc)
        except Exception as exc:
            return None, f"Unable to parse dataset: {exc}"

        if frame is None or frame.empty:
            return None, "The dataset is empty. Please upload a file with data rows."
        return frame, None

    def _deserialize_dataset(self, dataset: Any) -> "pd.DataFrame":
        if isinstance(dataset, str):
            return self._read_text_payload(dataset, file_name="dataset.csv", mime_type="text/csv")

        if not isinstance(dataset, dict):
            raise ValueError(self._unsupported_format_message())

        if isinstance(dataset.get("csv"), str):
            return pd.read_csv(StringIO(dataset["csv"]))

        if isinstance(dataset.get("rows"), list):
            return pd.DataFrame(dataset["rows"])

        file_name = str(dataset.get("name") or dataset.get("file_name") or "dataset").strip()
        mime_type = str(dataset.get("mime_type") or "").strip().lower()

        text_payload = dataset.get("text")
        if isinstance(text_payload, str):
            return self._read_text_payload(text_payload, file_name=file_name, mime_type=mime_type)

        base64_payload = dataset.get("base64")
        if isinstance(base64_payload, str):
            return self._read_binary_payload(base64_payload, file_name=file_name, mime_type=mime_type)

        raise ValueError(self._unsupported_format_message())

    def _read_text_payload(self, text: str, file_name: str, mime_type: str) -> "pd.DataFrame":
        extension = self._infer_extension(file_name=file_name, mime_type=mime_type)

        if extension == ".tsv":
            return pd.read_csv(StringIO(text), sep="\t")

        if extension in JSON_EXTENSIONS:
            if extension in {".jsonl", ".ndjson"}:
                return pd.read_json(StringIO(text), lines=True)
            return self._read_json_text(text)

        if extension in TEXT_TABLE_EXTENSIONS:
            return self._read_delimited_text(text, allow_single_column_fallback=True)

        # Fallback: attempt delimiter detection, then a single-column frame for plain text.
        return self._read_delimited_text(text, allow_single_column_fallback=True)

    def _read_binary_payload(self, payload: str, file_name: str, mime_type: str) -> "pd.DataFrame":
        try:
            decoded = base64.b64decode(payload, validate=True)
        except Exception as exc:
            raise ValueError("Could not decode the uploaded binary file.") from exc

        extension = self._infer_extension(file_name=file_name, mime_type=mime_type)
        stream = BytesIO(decoded)

        if extension in EXCEL_EXTENSIONS:
            try:
                return pd.read_excel(stream)
            except ImportError as exc:
                raise ValueError(
                    "Excel analysis requires openpyxl in the backend environment."
                ) from exc

        if extension in PARQUET_EXTENSIONS:
            try:
                return pd.read_parquet(stream)
            except ImportError as exc:
                raise ValueError(
                    "Parquet analysis requires pyarrow or fastparquet in the backend environment."
                ) from exc

        raise ValueError(self._unsupported_format_message())

    def _infer_extension(self, file_name: str, mime_type: str) -> str:
        extension = Path(file_name or "").suffix.lower()
        if extension:
            return extension
        if not mime_type:
            return ""
        return MIME_EXTENSION_HINTS.get(mime_type.split(";")[0].strip().lower(), "")

    def _read_delimited_text(
        self, text: str, allow_single_column_fallback: bool = False
    ) -> "pd.DataFrame":
        cleaned = text.lstrip("\ufeff").strip()
        if not cleaned:
            raise ValueError("The uploaded file is empty.")

        for options in ({"sep": None, "engine": "python"}, {}):
            try:
                frame = pd.read_csv(StringIO(cleaned), **options)
                if not frame.empty:
                    return frame
            except Exception:
                continue

        if allow_single_column_fallback:
            lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
            if lines:
                return pd.DataFrame({"value": lines})

        raise ValueError("Could not parse the uploaded text file into tabular data.")

    def _read_json_text(self, text: str) -> "pd.DataFrame":
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("The uploaded JSON file is empty.")

        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid JSON dataset content.") from exc

        if isinstance(payload, list):
            return pd.DataFrame(payload)

        if isinstance(payload, dict):
            if isinstance(payload.get("rows"), list):
                return pd.DataFrame(payload["rows"])

            if payload and all(isinstance(value, list) for value in payload.values()):
                try:
                    return pd.DataFrame(payload)
                except Exception:
                    pass

            return pd.json_normalize(payload)

        raise ValueError("Unsupported JSON structure for analysis.")

    @staticmethod
    def _unsupported_format_message() -> str:
        return (
            "Unsupported dataset format. Supported formats include CSV, TSV, TXT, "
            "JSON, JSONL, XLSX, and Parquet."
        )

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
