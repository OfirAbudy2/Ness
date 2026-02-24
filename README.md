# Portal Logins JSON to Parquet Validation

This project provides a script to validate and convert a JSON file of portal login records into two Parquet files: one for valid records and one for invalid records (with reasons).

## Features
- Reads a JSON file containing an array of login records or JSON Lines format.
- Validates each record according to:
  - `Duration` must be present, numeric, and non-negative
  - `Action` must be "login"
  - `Timestamp` must be a valid ISO datetime
  - `StudentID` must be present and non-empty
- Outputs two Parquet files:
  - `portal_logins_valid.parquet` (valid records)
  - `portal_logins_invalid.parquet` (invalid records, with `invalid_reason` column)

## Requirements
- Python 3.8+
- pandas
- pyarrow

Install requirements (if needed):
```bash
pip install pandas pyarrow
```

## Usage
Place your input JSON file (e.g., `portal_logins.json`) in the project folder.

Run the script from the project directory:
```bash
python Json_to_parquet_validation.py -i portal_logins.json
```

Or specify custom output paths:
```bash
python Json_to_parquet_validation.py \
  -i portal_logins.json \
  -v my_valid.parquet \
  -n my_invalid.parquet
```

### Output
- By default, output files are created in the same folder as the script.
- The script prints a summary and the full paths to the output files.

## Example
```
=== Summary ===
Total records:   500
Valid records:   475
Invalid records: 25

Invalid breakdown:
NEGATIVE_DURATION    15
MISSING_DURATION     10

Wrote files:
- C:/Users/lenovo/Dropbox/WonderStork/Ness/portal_logins_valid.parquet
- C:/Users/lenovo/Dropbox/WonderStork/Ness/portal_logins_invalid.parquet
```

## Notes
- The script works on both Windows and Linux. Default paths are set to the script's folder.
- If you get a `FileNotFoundError`, check that your input file exists and the path is correct.

---

For any questions or issues, please contact the project maintainer.
