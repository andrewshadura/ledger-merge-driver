"""
Integration test for ledger-merge-driver.

This test creates a real Git repository and tests the merge driver
in an end-to-end scenario.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from conftest import DRIVER_PATH, FIXTURES_DIR


@pytest.fixture
def git_repo():
    """Create and configure a temporary Git repository for testing."""
    assert DRIVER_PATH.exists(), f"Cannot find ledger-merge-driver at {DRIVER_PATH}"
    assert os.access(DRIVER_PATH, os.X_OK), f"ledger-merge-driver is not executable"

    # Save current directory to restore later
    original_dir = Path.cwd()

    try:
        # Create a temporary directory for testing
        with tempfile.TemporaryDirectory() as test_dir:
            test_dir_path = Path(test_dir)
            os.chdir(test_dir_path)

            # Initialize Git repo
            subprocess.run(['git', 'init'], check=True, capture_output=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.org'], check=True)
            subprocess.run(['git', 'config', 'user.name', 'Test User'], check=True)
            # Disable commit signing for tests
            subprocess.run(['git', 'config', 'commit.gpgsign', 'false'], check=True)

            # Configure the merge driver
            subprocess.run([
                'git', 'config', 'merge.ledger.driver',
                f'{DRIVER_PATH} %O %A %B'
            ], check=True)

            # Create .gitattributes
            with open('.gitattributes', 'w') as f:
                f.write('*.ledger merge=ledger\n')

            yield test_dir_path
    finally:
        # Always restore original directory
        os.chdir(original_dir)


def test_git_merge_integration(git_repo):
    """Test that the merge driver works correctly in a real Git merge scenario."""
    # Copy initial ledger file from fixture
    shutil.copy(FIXTURES_DIR / 'integration_initial.ledger', 'accounts.ledger')

    # Commit initial version
    subprocess.run(['git', 'add', '.gitattributes', 'accounts.ledger'], check=True)
    subprocess.run(['git', 'commit', '-m', 'Initial commit'], check=True)

    # Create branch for transaction A
    subprocess.run(['git', 'checkout', '-b', 'feature-a'], check=True)
    shutil.copy(FIXTURES_DIR / 'integration_feature_a.ledger', 'accounts.ledger')
    subprocess.run(['git', 'add', 'accounts.ledger'], check=True)
    subprocess.run(['git', 'commit', '-m', 'Add restaurant transaction'], check=True)

    # Go back to master and create branch for transaction B
    subprocess.run(['git', 'checkout', 'master'], check=True)
    subprocess.run(['git', 'checkout', '-b', 'feature-b'], check=True)
    shutil.copy(FIXTURES_DIR / 'integration_feature_b.ledger', 'accounts.ledger')
    subprocess.run(['git', 'add', 'accounts.ledger'], check=True)
    subprocess.run(['git', 'commit', '-m', 'Add transport transaction'], check=True)

    # Merge feature-a into feature-b (should trigger merge driver)
    result = subprocess.run(
        ['git', 'merge', 'feature-a', '-m', 'Merge feature-a'],
        capture_output=True,
        text=True
    )

    # The merge should succeed
    assert result.returncode == 0, f"Merge failed: {result.stderr}"

    # Check the merged result
    with open('accounts.ledger', 'r') as f:
        merged_content = f.read()

    # Verify both transactions are present
    assert '2025-02-10 Public Transport' in merged_content, \
        "Missing 'Public Transport' transaction from feature-b"
    assert '2025-02-20 Restaurant' in merged_content, \
        "Missing 'Restaurant' transaction from feature-a"

    # Verify chronological order
    lines = merged_content.split('\n')
    dates = []
    line_numbers = {}
    for i, line in enumerate(lines):
        if line.startswith('2025-'):
            date_str = line.split()[0]
            dates.append(date_str)
            line_numbers[date_str] = i

    # Check that 02-10 comes before 02-20
    assert line_numbers['2025-02-10'] < line_numbers['2025-02-20'], \
        "Transactions are not in chronological order"

    # Verify expected chronological order
    expected_dates = ['2025-01-15', '2025-02-01', '2025-02-10', '2025-02-20']
    assert dates == expected_dates, \
        f"Expected dates {expected_dates}, got {dates}"
