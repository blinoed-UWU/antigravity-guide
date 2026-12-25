#!/usr/bin/env python3
"""Read-only, exact-key reconciliation of two exports. No records or key values in output."""

import argparse
import json
import os
import sys
import warnings
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from types import SimpleNamespace

from inspect_table import NO_CACHE, UsageError, blank, data, numeric


def read_side(a):
    stats = {
        "rows": 0,
        "missing_keys": 0,
        "wrong_width": 0,
        "duplicate_keys": 0,
        "distinct_keys": 0,
        "unusable_amounts": 0,
    }
    # key -> [first record number, number of occurrences, bad width, amount]
    values = {}
    missing = []
    with data(a, stats) as stream:
        header = next(stream, None)
        if not header or all(map(blank, header)):
            raise UsageError("missing header")
        n = len(header)
        if n > 4096 or any(
            i is not None and not 1 <= i <= n for i in (a.key, a.amount)
        ):
            raise UsageError("use 1-based column indexes within the header")
        if a.key == a.amount:
            raise UsageError("choose different columns for key and amount")
        for idx, row in enumerate(stream, 2):
            if not row or (NO_CACHE not in row and all(map(blank, row))):
                continue
            stats["rows"] += 1
            malformed = len(row) != n
            stats["wrong_width"] += int(malformed)
            if a.key > len(row) or blank(row[a.key - 1]):
                stats["missing_keys"] += 1
                if len(missing) < a.rows:
                    missing.append(idx)
                continue
            key = str(row[a.key - 1]).strip()
            amount = None
            if a.amount is not None:
                if a.amount <= len(row) and not blank(row[a.amount - 1]):
                    try:
                        amount = numeric(row[a.amount - 1], a.decimal)
                    except (ValueError, TypeError, InvalidOperation):
                        pass
                if amount is None:
                    stats["unusable_amounts"] += 1
            if key in values:
                values[key][1] += 1
                values[key][2] |= malformed
                if values[key][1] == 2:
                    stats["duplicate_keys"] += 1
            else:
                values[key] = [idx, 1, malformed, amount]
    stats["distinct_keys"] = len(values)
    return stats, values, missing


def compare(args):
    def config(side):
        a = SimpleNamespace(file=getattr(args, side), rows=args.rows)
        for name in ("key", "amount", "sheet", "delimiter", "decimal", "encoding"):
            setattr(a, name, getattr(args, side + "_" + name))
        return a

    if not args.left.is_file() or not args.right.is_file():
        raise UsageError("select two regular files")
    if os.path.samefile(args.left, args.right) and (
        not args.left_sheet
        or not args.right_sheet
        or args.left_sheet == args.right_sheet
    ):
        raise UsageError("select different exports or two distinct sheets")
    lstat, left, lmissing = read_side(config("left"))
    rstat, right, rmissing = read_side(config("right"))
    amounts = args.left_amount is not None
    outcome = {"left": lstat, "right": rstat}
    examples = []

    def record(reason, lrow=None, rrow=None):
        if len(examples) < args.rows:
            examples.append({"reason": reason, "left": lrow, "right": rrow})

    for i in lmissing:
        record("missing_key", i)
    for i in rmissing:
        record("missing_key", None, i)
    cnt = Counter()
    delta = Decimal(0)
    for key, (idx, count, malformed, amount) in left.items():
        if key not in right:
            cnt["left_only"] += 1
            record("left_only", idx)
            continue
        cnt["shared_keys"] += 1
        ridx, rcount, rmalformed, other = right[key]
        if count > 1 or rcount > 1 or malformed or rmalformed:
            cnt["ambiguous_shared"] += 1
            record("duplicate" if max(count, rcount) > 1 else "wrong_width", idx, ridx)
            continue
        cnt["unambiguous_shared"] += 1
        if not amounts:
            continue
        if amount is None or other is None:
            cnt["unknown_amounts"] += 1
            record("unusable_amount", idx, ridx)
            continue
        delta += other - amount
        if amount != other:
            cnt["different_amounts"] += 1
            record("different_amount", idx, ridx)
        else:
            cnt["equal_amounts"] += 1
    for key, item in right.items():
        if key not in left:
            cnt["right_only"] += 1
            record("right_only", None, item[0])
    for name in (
        "left_only",
        "right_only",
        "shared_keys",
        "ambiguous_shared",
        "unambiguous_shared",
    ):
        outcome[name] = cnt[name]
    if amounts:
        for name in ("different_amounts", "equal_amounts", "unknown_amounts"):
            outcome[name] = cnt[name]
        outcome["comparable_delta_right_minus_left"] = (
            format(delta, "f")
            if cnt["equal_amounts"] + cnt["different_amounts"]
            else None
        )
    outcome["needs_review"] = bool(
        not cnt["unambiguous_shared"]
        or cnt["left_only"]
        or cnt["right_only"]
        or cnt["ambiguous_shared"]
        or cnt["different_amounts"]
        or cnt["unknown_amounts"]
        or any(
            st.get(k, 0)
            for st in (lstat, rstat)
            for k in (
                "missing_keys",
                "wrong_width",
                "duplicate_keys",
                "excel_errors",
                "uncached_formulas",
            )
        )
    )
    if args.rows:
        outcome["examples"] = examples
    return outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for side in ("left", "right"):
        parser.add_argument(side, type=Path)
        flag = "--" + side + "-"
        parser.add_argument(flag + "key", type=int, required=True)
        parser.add_argument(flag + "amount", type=int)
        parser.add_argument(flag + "sheet")
        parser.add_argument(flag + "delimiter")
        parser.add_argument(flag + "decimal", choices=(".", ","), default=".")
        parser.add_argument(flag + "encoding", default="utf-8-sig")
    parser.add_argument(
        "--rows",
        type=int,
        default=0,
        help="Show up to 100 example record numbers. The header counts as record 1.",
    )
    args = parser.parse_args()
    if (args.left_amount is None) != (args.right_amount is None):
        parser.error("specify both amount columns or neither")
    if not 0 <= args.rows <= 100:
        parser.error("choose between 0 and 100 examples")
    warnings.filterwarnings("ignore", module="openpyxl.*")
    with localcontext() as ctx:
        ctx.prec = 96
        print(json.dumps(compare(args), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except UsageError as exc:
        sys.exit(str(exc))
    except UnicodeError:
        sys.exit("Cannot decode input. Check input encodings.")
    except Exception as exc:  # noqa: BLE001 - avoid exposing raw input from parser exceptions
        sys.exit("Could not compare files: " + type(exc).__name__)
