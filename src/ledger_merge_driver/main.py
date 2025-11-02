"""
Git merge driver for ledger files.

Usage:
    ledger-merge-driver BASE CURRENT OTHER [OUTPUT]

Where:
    BASE    - ancestor's version (%O)
    CURRENT - current version (%A)
    OTHER   - other branch's version (%B)
    OUTPUT  - output file (optional, defaults to CURRENT)
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime
from functools import total_ordering
from pathlib import Path
from typing import NamedTuple, Optional


@total_ordering
class Transaction(NamedTuple):
    """A single ledger transaction with its date and raw text."""

    date: datetime
    text: str
    line_number: int
    has_leading_blank: bool = False  # Whether this transaction had a leading blank line

    def __lt__(self, other: Transaction) -> bool:
        """Sort by date, then by original line number for stability."""
        if not isinstance(other, Transaction):
            return NotImplemented
        if self.date != other.date:
            return self.date < other.date
        return self.line_number < other.line_number


def parse_ledger_file(filepath: str | Path) -> tuple[list[Transaction], list[str]]:
    """
    Parse a ledger file into transactions and preamble.

    Args:
        filepath: Path to the ledger file

    Returns:
        Tuple of (transactions, preamble_lines)
        - transactions: List of Transaction objects
        - preamble_lines: Non-transaction content at the beginning of the file

    Raises:
        OSError: If file cannot be read
        ValueError: If file encoding is invalid
    """
    transactions: list[Transaction] = []
    preamble: list[str] = []
    current_transaction: list[str] = []
    current_date: Optional[datetime] = None
    current_line_number = 0
    current_has_leading_blank = False
    current_trailing_blanks = 0  # Number of trailing blank lines in current transaction
    in_transaction = False
    pending_lines: list[str] = []  # Lines between transactions to attach to next transaction

    # Common date patterns in ledger files
    # Matches: YYYY/MM/DD, YYYY-MM-DD
    date_pattern = re.compile(r"^(\d{4})[/-](\d{2})[/-](\d{2})\b")

    try:
        filepath = Path(filepath)
        with filepath.open("r", encoding="utf-8") as f:
            lines = f.readlines()
    except OSError as e:
        print(f"Error reading file {filepath}: {e}", file=sys.stderr)
        raise

    for i, line in enumerate(lines):
        # Check if line starts a new transaction (begins with a date)
        match = date_pattern.match(line.strip())

        if match and not line.startswith((" ", "\t")):
            # Save previous transaction if exists
            if current_transaction and current_date:
                transaction_text = "".join(current_transaction)
                transactions.append(
                    Transaction(current_date, transaction_text, current_line_number, current_has_leading_blank)
                )

            # Start new transaction
            year, month, day = (
                int(match.group(1)),
                int(match.group(2)),
                int(match.group(3)),
            )
            try:
                current_date = datetime(year, month, day)
                # Check if this transaction has leading blank lines
                # Either from pending_lines or from the previous transaction's trailing blanks
                current_has_leading_blank = (any(not l.strip() for l in pending_lines) or
                                              current_trailing_blanks > 0)
                # Prepend any pending inter-transaction lines to this transaction
                current_transaction = pending_lines + [line]
                pending_lines = []
                current_trailing_blanks = 0
                current_line_number = i
                in_transaction = True
            except ValueError:
                # Invalid date, treat as preamble if we haven't seen transactions yet
                if not transactions:
                    preamble.append(line)
                else:
                    # Add to pending lines to attach to next transaction
                    pending_lines.append(line)
        elif in_transaction:
            if is_transaction_continuation(line):
                current_transaction.append(line)
                # Track trailing blank lines
                if not line.strip():
                    current_trailing_blanks += 1
                else:
                    current_trailing_blanks = 0
            else:
                # Non-indented, non-date line ends the transaction
                if current_transaction and current_date:
                    transaction_text = "".join(current_transaction)
                    transactions.append(
                        Transaction(current_date, transaction_text, current_line_number, current_has_leading_blank)
                    )
                    current_transaction = []
                    current_date = None
                    current_has_leading_blank = False
                    in_transaction = False
                # Add to pending lines to attach to next transaction
                if not transactions:
                    preamble.append(line)
                else:
                    pending_lines.append(line)
        else:
            # Add to preamble if we haven't seen any transactions yet
            if not transactions:
                preamble.append(line)
            else:
                # Add to pending lines to attach to next transaction
                pending_lines.append(line)

    # Don't forget the last transaction
    if current_transaction and current_date:
        transaction_text = "".join(current_transaction)
        transactions.append(
            Transaction(current_date, transaction_text, current_line_number, current_has_leading_blank)
        )

    return transactions, preamble


def is_transaction_continuation(line: str) -> bool:
    """Check if a line is part of a transaction."""
    stripped = line.strip()
    # Empty lines are included as trailing blank lines of the transaction.
    # This keeps each transaction self-contained with its spacing.
    # We also track them separately (current_trailing_blanks) so the NEXT
    # transaction knows it had leading blank lines in the source file.
    if not stripped:
        return True
    # Indented lines (postings) are part of the transaction
    if line.startswith((" ", "\t")):
        return True
    # Non-indented comments/directives END the transaction
    # (they're inter-transaction content, not part of the transaction)
    return False


def merge_ledger_files(
    base_file: str | Path,
    ours_file: str | Path,
    theirs_file: str | Path,
    output_file: str | Path,
) -> None:
    """
    Merge three ledger files using a 3-way merge algorithm.

    The merge algorithm:
    1. Keeps all transactions from "ours" (current branch state)
    2. Adds transactions from "theirs" that are not in "base" (new in their branch)
    3. Results are sorted chronologically

    Args:
        base_file: Path to the common ancestor version
        ours_file: Path to the current branch version
        theirs_file: Path to the other branch version
        output_file: Path where the merged result should be written

    Raises:
        OSError: If files cannot be read or written
    """
    # Parse all three files
    base_transactions, _ = parse_ledger_file(base_file)
    ours_transactions, ours_preamble = parse_ledger_file(ours_file)
    theirs_transactions, _ = parse_ledger_file(theirs_file)

    # Create sets of transaction texts for efficient lookups
    # Use stripped text content for comparison to ignore whitespace differences
    base_texts = {t.text.strip() for t in base_transactions}

    # Build a mapping from text to transaction for deduplication
    ours_map = {t.text.strip(): t for t in ours_transactions}
    theirs_map = {t.text.strip(): t for t in theirs_transactions}

    # Proper 3-way merge algorithm:
    # 1. Start with all transactions from "ours"
    # 2. Add transactions from "theirs" that are NOT in "base" (new additions in their branch)
    all_transactions: list[Transaction] = list(ours_transactions)

    # Add new transactions from theirs (in theirs but not in base)
    for text_key, transaction in theirs_map.items():
        if text_key not in base_texts and text_key not in ours_map:
            all_transactions.append(transaction)

    # Sort by date (and original line number for stability)
    all_transactions.sort()

    # Use the preamble from ours (current branch)
    # This preserves any account definitions, price history, etc.
    write_merged_file(output_file, ours_preamble, all_transactions)


def write_merged_file(
    output_file: str | Path,
    preamble: list[str],
    transactions: list[Transaction],
) -> None:
    """
    Write the merged ledger file.

    Preserves the exact spacing style from the original files - any blank lines
    between transactions that were in the input will be preserved in the output.
    Leading blank lines are preserved even when merging transactions from different files.
    """
    output_file = Path(output_file)
    with output_file.open("w", encoding="utf-8") as f:
        # Write preamble exactly as parsed (includes any blank lines)
        for line in preamble:
            f.write(line)

        # Write all transactions in chronological order
        # Each transaction's text already includes any trailing blank lines
        # that were present in the original file, so we preserve spacing exactly
        prev_transaction = None
        for transaction in transactions:
            # If this transaction had a leading blank line in its source file,
            # ensure there's a blank line before it even if the previous transaction
            # doesn't have a trailing blank line
            if transaction.has_leading_blank and prev_transaction is not None:
                if not prev_transaction.text.endswith("\n\n"):
                    f.write("\n")

            f.write(transaction.text)
            # Ensure the transaction ends with at least one newline
            if not transaction.text.endswith("\n"):
                f.write("\n")

            prev_transaction = transaction


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Git merge driver for ledger accounting files."
    )
    parser.add_argument("base", help="Ancestor version (%%O)")
    parser.add_argument("current", help="Current version (%%A)")
    parser.add_argument("other", help="Other branch version (%%B)")
    parser.add_argument(
        "output", nargs="?",
        help="Output file (defaults to current file)"
    )

    args = parser.parse_args()

    try:
        output_file = args.output if args.output else args.current
        merge_ledger_files(args.base, args.current, args.other, output_file)
        sys.exit(0)
    except Exception as e:
        print(f"Merge failed: {e}", file=sys.stderr)
        sys.exit(1)
