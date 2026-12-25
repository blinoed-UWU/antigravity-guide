#!/usr/bin/env python3
"""Read-only, streaming CSV/TSV/XLSX profile. No cell samples or network calls."""

import argparse
import csv
import json
import re
import sys
import warnings
import zipfile
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path


class UsageError(Exception):
    pass


def check_size(p):
    if not p.is_file():
        raise UsageError("input must be a regular file")
    with zipfile.ZipFile(p) as z:
        if sum(i.file_size for i in z.infolist()) > 1024**3:
            raise UsageError(
                "Workbook over 1 GiB uncompressed. Inspect in smaller parts."
            )


NO_CACHE = object()


def numeric(value, decimal):
    if isinstance(value, bool):
        raise TypeError()
    if isinstance(value, (int, float, Decimal)):
        x = Decimal(str(value))
    else:
        text = str(value).strip().replace("\u00a0", " ").replace("\u202f", " ")
        if not re.fullmatch(
            r"[+-]?(?:[0-9]+|[0-9]{1,3}(?: [0-9]{3})+)(?:"
            + re.escape(decimal)
            + r"[0-9]+)?",
            text,
        ):
            raise ValueError()
        x = Decimal(text.replace(" ", "").replace(decimal, "."))
    if not x.is_finite() or x.adjusted() > 40 or x.as_tuple().exponent < -24:
        raise ValueError()
    return x


@contextmanager
def data(a, report):
    p = a.file
    if not p.is_file():
        raise UsageError("input must be a regular file")
    if p.suffix.lower() in {".xlsx", ".xlsm", ".xltx"}:
        import openpyxl

        check_size(p)
        wb = openpyxl.load_workbook(p, read_only=True, data_only=True, keep_links=False)
        try:
            if a.sheet is None and len(wb.sheetnames) != 1:
                raise UsageError(
                    "select a worksheet with --sheet, optionally use --sheets"
                )
            if a.sheet is not None and a.sheet not in wb.sheetnames:
                raise UsageError("unknown worksheet")
            ws = wb[a.sheet or wb.sheetnames[0]]
            report["format"] = "Excel cached values"
            if ws.max_column and ws.max_column > 4096:
                raise UsageError("over 4096 columns")
            raw = openpyxl.load_workbook(
                p, read_only=True, data_only=False, keep_links=False
            )
            try:
                report.update(formulas=0, uncached_formulas=0, excel_errors=0)

                def pairs():
                    # A surprising number of valid spreadsheets declare an A1-only
                    # dimension. Parse the XML stream rather than trusting this hint.
                    ws.reset_dimensions()
                    other_sheet = raw[ws.title]
                    other_sheet.reset_dimensions()
                    width = None
                    for cells, fields in zip(
                        ws.iter_rows(), other_sheet.iter_rows(), strict=True
                    ):
                        if len(cells) > 4096:
                            raise UsageError("over 4096 columns")
                        row = [c.value for c in cells]
                        for i, c in enumerate(fields):
                            if c.data_type == "f":
                                report["formulas"] += 1
                                if row[i] is None:
                                    row[i] = NO_CACHE
                                    report["uncached_formulas"] += 1
                            if c.data_type == "e" or cells[i].data_type == "e":
                                report["excel_errors"] += 1
                                row[i] = NO_CACHE
                        if width is None:
                            width = len(row)
                        if len(row) < width:
                            row.extend([None] * (width - len(row)))
                        elif len(row) > width and all(v is None for v in row[width:]):
                            del row[width:]
                        yield row

                yield pairs()
            finally:
                raw.close()
        finally:
            wb.close()
    else:
        if a.sheet:
            raise UsageError("--sheet is for workbooks only")
        with p.open("r", encoding=a.encoding, newline="") as f:
            sample = f.read(32768)
            if "\0" in sample:
                raise UsageError("binary or unexpected encoding")
            f.seek(0)
            sep = "\t" if a.delimiter in ("tab", r"\t") else a.delimiter
            if not sep and p.suffix.lower() == ".tsv":
                sep = "\t"
            if not sep:
                try:
                    sep = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
                except csv.Error:
                    if any(c in sample for c in ",;\t|"):
                        raise UsageError("ambiguous CSV, specify --delimiter")
                    sep = ","
            if len(sep) != 1:
                raise UsageError("specify one delimiter or tab")
            report.update(format="delimited", delimiter=sep, encoding=a.encoding)
            yield csv.reader(f, delimiter=sep, strict=True)


def blank(v):
    return v is NO_CACHE or v is None or not str(v).strip()


def profile(a):
    report = {}
    with data(a, report) as rows, localcontext() as ctx:
        ctx.prec = 96
        header = next(rows, None)
        if not header or all(map(blank, header)):
            raise UsageError("missing header")
        n = len(header)
        if n > 4096 or any(i is not None and not 1 <= i <= n for i in (a.key, a.sum)):
            raise UsageError("check column indexes (1-based, maximum 4096 columns)")
        names = [str(v).strip() if not blank(v) else "" for v in header]
        report.update(
            columns=n,
            empty_headers=names.count(""),
            duplicate_headers=n - len(set(names)),
            rows=0,
            blank_rows=0,
            wrong_width=0,
        )
        if a.names:
            report["headers"] = names
        empty = [0] * n
        seen = set()
        repeated = 0
        total = Decimal(0)
        used = invalid = 0
        for row in rows:
            if not row or (NO_CACHE not in row and all(map(blank, row))):
                report["blank_rows"] += 1
                continue
            report["rows"] += 1
            if len(row) != n:
                report["wrong_width"] += 1
            for i in range(n):
                if i >= len(row) or blank(row[i]):
                    empty[i] += 1
            if a.key and a.key <= len(row) and not blank(row[a.key - 1]):
                key = str(row[a.key - 1]).strip()
                if key in seen:
                    repeated += 1
                else:
                    seen.add(key)
            if a.sum and a.sum <= len(row) and not blank(row[a.sum - 1]):
                try:
                    total += numeric(row[a.sum - 1], a.decimal)
                except (TypeError, ValueError, InvalidOperation):
                    invalid += 1
                else:
                    used += 1
        report["missing_by_column"] = empty
        if a.key:
            report["key"] = {
                "column": a.key,
                "distinct": len(seen),
                "missing": empty[a.key - 1],
                "repeat_rows": repeated,
                "needs_review": bool(
                    repeated or empty[a.key - 1] or report["wrong_width"]
                ),
            }
        if a.sum:
            report["sum"] = {
                "column": a.sum,
                "scope": "all numeric rows before any deduplication",
                "total": format(total, "f") if used else None,
                "numeric_rows": used,
                "invalid": invalid,
                "missing": empty[a.sum - 1],
                "partial": bool(
                    invalid or empty[a.sum - 1] or report["wrong_width"] or not used
                ),
            }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--encoding", default="utf-8-sig")
    parser.add_argument("--delimiter")
    parser.add_argument("--decimal", choices=(".", ","), default=".")
    parser.add_argument("--key", type=int)
    parser.add_argument("--sum", type=int)
    parser.add_argument("--sheet")
    parser.add_argument("--names", action="store_true")
    parser.add_argument("--sheets", action="store_true")
    a = parser.parse_args()
    warnings.filterwarnings("ignore", module="openpyxl.*")
    if a.sheets:
        import openpyxl

        check_size(a.file)
        wb = openpyxl.load_workbook(
            a.file, read_only=True, keep_links=False, data_only=True
        )
        try:
            report = {"sheets": wb.sheetnames}
        finally:
            wb.close()
    else:
        report = profile(a)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except UnicodeError:
        sys.exit("Cannot decode input. Check --encoding.")
    except UsageError as exc:
        sys.exit(str(exc))
    except Exception as exc:  # noqa: BLE001 - never expose cell contents from a parser error
        sys.exit("Could not inspect input: " + type(exc).__name__)
