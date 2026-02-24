"""
Step 2: Clean portal logins JSON -> 2 Parquet files (valid + invalid)

Rules:
- Invalid if Duration is missing/empty/null OR cannot be parsed to int OR < 0
- Invalid if Action != "login"
- Invalid if Timestamp cannot be parsed as ISO datetime
- Invalid if StudentID missing/empty

Outputs:
- portal_logins_valid.parquet
- portal_logins_invalid.parquet (includes invalid_reason)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

import pandas as pd


# ----------------------------
# 1) IO
# ----------------------------
def load_json_records(input_path: str | Path) -> List[Dict[str, Any]]:
    """
    Loads a JSON file that contains either:
      - a JSON array of objects  (your current file)
      - OR JSON Lines (one object per line)
    Returns: list[dict]
    """
    input_path = Path(input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    text = input_path.read_text(encoding="utf-8").strip()
    if not text:
        return []

    # Try JSON array first
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return [r for r in data if isinstance(r, dict)]
        raise ValueError("JSON root is not a list")
    except json.JSONDecodeError:
        # Fallback: JSON Lines
        records: List[Dict[str, Any]] = []
        with input_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                if isinstance(obj, dict):
                    records.append(obj)
        return records


# ----------------------------
# 2) Validation helpers
# ----------------------------
def _is_blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def parse_timestamp(ts: Any) -> Tuple[Optional[pd.Timestamp], Optional[str]]:
    """
    Parse ISO timestamp -> pd.Timestamp (UTC-aware if possible).
    Returns: (parsed_timestamp, invalid_reason_if_any)
    """
    if _is_blank(ts):
        return None, "MISSING_TIMESTAMP"

    try:
        parsed = pd.to_datetime(ts, utc=True, errors="raise")
        return parsed, None
    except Exception:
        return None, "BAD_TIMESTAMP"


def parse_duration(d: Any) -> Tuple[Optional[int], Optional[str]]:
    """
    Parse duration to int seconds, validate non-negative.
    Returns: (duration_int, invalid_reason_if_any)
    """
    if d not in [0] and _is_blank(d):
        return None, "MISSING_DURATION"

    try:
        # Accept int/float/numeric strings
        dur = int(float(d))
    except Exception:
        return None, "BAD_DURATION_TYPE"

    if dur < 0:
        return None, "NEGATIVE_DURATION"

    return dur, None


def validate_record(rec: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
    """
    Validate a single record and normalize fields.
    Returns: (is_valid, normalized_record_with_optional_invalid_reason)
    """
    student_id = rec.get("StudentID")
    ts_raw = rec.get("Timestamp")
    action = rec.get("Action")
    duration_raw = rec.get("Duration", None)

    # StudentID
    if _is_blank(student_id):
        out = {
            "StudentID": student_id,
            "Timestamp": ts_raw,
            "Action": action,
            "Duration": duration_raw,
            "invalid_reason": "MISSING_STUDENT_ID",
        }
        return False, out

    # Action must be login
    if action != "login":
        out = {
            "StudentID": student_id,
            "Timestamp": ts_raw,
            "Action": action,
            "Duration": duration_raw,
            "invalid_reason": "BAD_ACTION",
        }
        return False, out

    # Timestamp
    ts_parsed, ts_err = parse_timestamp(ts_raw)
    if ts_err:
        out = {
            "StudentID": student_id,
            "Timestamp": ts_raw,
            "Action": action,
            "Duration": duration_raw,
            "invalid_reason": ts_err,
        }
        return False, out

    # Duration
    dur_parsed, dur_err = parse_duration(duration_raw)
    if dur_err:
        out = {
            "StudentID": student_id,
            "Timestamp": ts_raw,
            "Action": action,
            "Duration": duration_raw,
            "invalid_reason": dur_err,
        }
        return False, out

    # Valid normalized record
    out = {
        "StudentID": str(student_id).strip(),
        "Timestamp": ts_parsed,  # store as datetime in parquet
        "Action": "login",
        "Duration": dur_parsed,
    }
    return True, out


# ----------------------------
# 3) Transform
# ----------------------------
def split_valid_invalid(records: List[Dict[str, Any]]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns: (valid_df, invalid_df)
    invalid_df includes invalid_reason.
    """
    valid_rows: List[Dict[str, Any]] = []
    invalid_rows: List[Dict[str, Any]] = []

    for rec in records:
        is_valid, out = validate_record(rec)
        if is_valid:
            valid_rows.append(out)
        else:
            invalid_rows.append(out)

    valid_df = pd.DataFrame(valid_rows)
    invalid_df = pd.DataFrame(invalid_rows)

    # Ensure stable columns even when empty
    if valid_df.empty:
        valid_df = pd.DataFrame(columns=["StudentID", "Timestamp", "Action", "Duration"])
    if invalid_df.empty:
        invalid_df = pd.DataFrame(columns=["StudentID", "Timestamp", "Action", "Duration", "invalid_reason"])

    return valid_df, invalid_df


# ----------------------------
# 4) Output
# ----------------------------
def write_parquet(df: pd.DataFrame, output_path: str | Path) -> None:
    """
    Writes DataFrame to parquet.
    Requires: pyarrow or fastparquet installed.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, index=False)


def print_summary(valid_df: pd.DataFrame, invalid_df: pd.DataFrame) -> None:
    total = len(valid_df) + len(invalid_df)
    print("=== Summary ===")
    print(f"Total records:   {total}")
    print(f"Valid records:   {len(valid_df)}")
    print(f"Invalid records: {len(invalid_df)}")

    if len(invalid_df) > 0 and "invalid_reason" in invalid_df.columns:
        print("\nInvalid breakdown:")
        print(invalid_df["invalid_reason"].value_counts(dropna=False).to_string())


# ----------------------------
# 5) Runner
# ----------------------------
def run(
    input_json_path: str | Path,
    valid_parquet_path: str | Path,
    invalid_parquet_path: str | Path,
) -> None:
    records = load_json_records(input_json_path)
    valid_df, invalid_df = split_valid_invalid(records)

    write_parquet(valid_df, valid_parquet_path)
    write_parquet(invalid_df, invalid_parquet_path)

    print_summary(valid_df, invalid_df)
    print("\nWrote files:")
    print(f"- {Path(valid_parquet_path).resolve()}")
    print(f"- {Path(invalid_parquet_path).resolve()}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    # Defaults placed in the script directory so outputs are created under the project folder
    script_dir = Path(__file__).resolve().parent
    default_input = script_dir / "portal_logins.json"
    default_valid = script_dir / "portal_logins_valid.parquet"
    default_invalid = script_dir / "portal_logins_invalid.parquet"

    parser.add_argument("-i", "--input", default=str(default_input), help="input json path")
    parser.add_argument("-v", "--valid", default=str(default_valid), help="valid parquet path")
    parser.add_argument("-n", "--invalid", default=str(default_invalid), help="invalid parquet path")
    args = parser.parse_args()
    run(input_json_path=args.input, valid_parquet_path=args.valid, invalid_parquet_path=args.invalid)