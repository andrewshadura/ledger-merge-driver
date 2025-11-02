"""Shared helpers for ledger-merge-driver tests."""

import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple


DRIVER_PATH = Path(__file__).parent.parent / 'ledger-merge-driver'
FIXTURES_DIR = Path(__file__).parent / 'fixtures'


class MergeSetup(NamedTuple):
    """Test setup for merge operations."""
    tmpdir: Path
    base_file: Path
    ours_file: Path
    theirs_file: Path


@contextmanager
def setup_merge_test(fixture_prefix: str):
    """
    Set up a merge test with fixture files.

    Args:
        fixture_prefix: Prefix for fixture files (e.g., 'empty' for empty_base.ledger)

    Yields:
        MergeSetup with paths to temporary test files
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        base_file = tmpdir / 'base.ledger'
        ours_file = tmpdir / 'ours.ledger'
        theirs_file = tmpdir / 'theirs.ledger'

        shutil.copy(FIXTURES_DIR / f'{fixture_prefix}_base.ledger', base_file)
        shutil.copy(FIXTURES_DIR / f'{fixture_prefix}_ours.ledger', ours_file)
        shutil.copy(FIXTURES_DIR / f'{fixture_prefix}_theirs.ledger', theirs_file)

        yield MergeSetup(tmpdir, base_file, ours_file, theirs_file)


def run_merge(setup: MergeSetup):
    """Run the merge driver on a test setup."""
    return subprocess.run([
        sys.executable,
        str(DRIVER_PATH),
        str(setup.base_file), str(setup.ours_file), str(setup.theirs_file)
    ], capture_output=True, text=True)
