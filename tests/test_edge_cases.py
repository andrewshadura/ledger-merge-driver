"""Edge case tests for ledger-merge-driver."""

from conftest import setup_merge_test, run_merge


def test_empty_base_file():
    """Test merging when base file is empty (new file scenario)."""
    with setup_merge_test('empty') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # Both transactions should be present
        assert '2025/01/01 Initial Balance' in content
        assert '2025-01-15 First Purchase' in content
        # Preamble from ours should be preserved
        assert '; Starting a new ledger' in content


def test_preamble_only_files():
    """Test merging files with only preamble and no transactions."""
    with setup_merge_test('preamble_only') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # Preamble from ours should be preserved
        assert 'account Expenses:Food' in content
        # Should not crash with no transactions
        assert 'account Assets:Bank' in content


def test_same_date_transactions():
    """Test that transactions with same date maintain stable sort order."""
    with setup_merge_test('same_date') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # All transactions should be present
        expected_transactions = [
            'Transaction A',
            'Transaction B',
            'Transaction C (ours)',
            'Transaction D (theirs)'
        ]
        for expected_transaction in expected_transactions:
            assert expected_transaction in content, f"Missing '{expected_transaction}' transaction"


def test_duplicate_transactions():
    """Test that duplicate transactions are properly deduplicated."""
    with setup_merge_test('duplicate') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # Should have the duplicate transaction only once
        # Count occurrences of "Duplicate Transaction"
        count = content.count('2025-02-01 Duplicate Transaction')
        assert count == 1, f"Expected 1 occurrence of duplicate transaction, found {count}"


def test_no_preamble():
    """Test merging files that have no preamble (start directly with transactions)."""
    with setup_merge_test('no_preamble') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # All three transactions should be present
        assert '2025/01/01 Starting transaction' in content
        assert '2025/01/05 Purchase' in content
        assert '2025/01/10 Payment' in content

        # Verify chronological order - extract all transaction lines
        lines = content.split('\n')
        transactions = []
        for line in lines:
            if 'Starting transaction' in line or 'Purchase' in line or 'Payment' in line:
                transactions.append(line.split()[1])  # Get the description

        # Verify they appear in the correct order
        assert transactions == ['Starting', 'Purchase', 'Payment'], \
            f"Transactions not in chronological order: {transactions}"


def test_inter_transaction_comments_preserved():
    """Test that comments between transactions are preserved with next transaction."""
    with setup_merge_test('comments_between') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # Both new transactions should be present
        assert '2025/02/15 New transaction (theirs)' in content
        assert '2025-03-01 New transaction (ours)' in content

        expected_comments = [
            # Inter-transaction comments should be preserved
            '; Comment before new transaction (ours)',
            '; Comment before new transaction (theirs)',
            'Comment between transactions',
            # Preamble comment should be preserved
            '; Preamble comment',
        ]

        # All transactions should be present
        expected_transactions = [
            'First transaction',
            'Second transaction',
            'New transaction (theirs)',
            'New transaction (ours)'
        ]
        for expected_transaction in expected_comments + expected_transactions:
            assert expected_transaction in content, f"Missing '{expected_transaction}' line"

        # No duplicate transactions (from ours, uses hyphens)
        transaction_count = content.count('Second transaction')
        assert transaction_count == 1, f"Expected 1 occurrence of second transaction, found {transaction_count}"



def test_successive_entries_no_blank_lines():
    """Test merging entries with no blank lines between them."""
    with setup_merge_test('successive_entries') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # All transactions should be present
        expected_transactions = [
            '2025-01-15 Opening Balance',
            '2025-02-01 Supermarket',
            '2025-02-20 Restaurant',
            '2025-02-25 Public Transport'
        ]
        for expected_transaction in expected_transactions:
            assert expected_transaction in content, f"Missing '{expected_transaction}' transaction"

        # Verify chronological order
        lines = content.split('\n')
        dates = []
        for line in lines:
            if line.startswith('2025-'):
                date_str = line.split()[0]
                dates.append(date_str)

        expected = ['2025-01-15', '2025-02-01', '2025-02-20', '2025-02-25']
        assert dates == expected, f"Expected {expected}, got {dates}"

        # Verify that NO blank lines are added between transactions
        # when the input files don't have them
        lines = content.split('\n')

        # Find the line with "Opening Balance"
        opening_idx = next(i for i, line in enumerate(lines) if 'Opening Balance' in line)
        # The transaction should have 3 lines (date, posting1, posting2)
        # and then immediately the next transaction with no blank line
        supermarket_idx = next(i for i, line in enumerate(lines) if 'Supermarket' in line)
        assert supermarket_idx == opening_idx + 3, \
            f"Expected Supermarket immediately after Opening Balance (no blank line)"

        restaurant_idx = next(i for i, line in enumerate(lines) if 'Restaurant' in line)
        assert restaurant_idx == supermarket_idx + 3, \
            f"Expected Restaurant immediately after Supermarket (no blank line)"

        transport_idx = next(i for i, line in enumerate(lines) if 'Transport' in line)
        assert transport_idx == restaurant_idx + 3, \
            f"Expected Transport immediately after Restaurant (no blank line)"


def test_mixed_spacing_styles():
    """Test that mixed spacing styles are preserved (no lines, one line, multiple lines)."""
    with setup_merge_test('mixed_spacing') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # All transactions should be present
        expected_transactions = [
            '2025-01-01 Transaction A',
            '2025-01-02 Transaction B',
            '2025-01-03 Transaction C (ours)',
            '2025-01-04 Transaction D (theirs)'
        ]
        for expected_transaction in expected_transactions:
            assert expected_transaction in content, f"Missing '{expected_transaction}' transaction"

        lines = content.split('\n')

        # Find transaction positions
        a_idx = next(i for i, line in enumerate(lines) if 'Transaction A' in line)
        b_idx = next(i for i, line in enumerate(lines) if 'Transaction B' in line)
        c_idx = next(i for i, line in enumerate(lines) if 'Transaction C' in line)
        d_idx = next(i for i, line in enumerate(lines) if 'Transaction D' in line)

        # A to B: NO blank line (from ours)
        assert b_idx == a_idx + 3, \
            f"Expected B immediately after A (no blank line), got {b_idx - a_idx - 3} blank lines"

        # B to C: ONE blank line (from ours)
        assert c_idx == b_idx + 4, \
            f"Expected C with 1 blank line after B, got {c_idx - b_idx - 3} blank lines"

        # C to D: TWO blank lines (from ours, as C has 2 trailing blank lines)
        assert d_idx == c_idx + 5, \
            f"Expected D with 2 blank lines after C, got {d_idx - c_idx - 3} blank lines"


def test_three_way_merge_algorithm():
    """Test that proper 3-way merge algorithm is used (not simple union).

    Scenario:
    - Base has: A, B, C
    - Ours has: A, C, D (deleted B, added D)
    - Theirs has: A, B, E (deleted C, added E)

    Expected result:
    - A (common to all)
    - C (we kept it, theirs deleted it - ours wins)
    - D (new in ours)
    - E (new in theirs, not in base)

    Should NOT include:
    - B (we deleted it in ours)
    """
    with setup_merge_test('three_way_merge') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # Should include:
        assert 'Transaction A (common)' in content, "Common transaction A missing"
        assert 'Transaction C (deleted in theirs)' in content, "Transaction C from ours missing"
        assert 'Transaction D (new in ours)' in content, "New transaction D from ours missing"
        assert 'Transaction E (new in theirs)' in content, "New transaction E from theirs missing"

        # Should NOT include (we deleted it):
        assert 'Transaction B (deleted in ours)' not in content, \
            "Transaction B should not be included (deleted in ours)"

        # Verify chronological order
        lines = content.split('\n')
        dates = []
        for line in lines:
            if line.startswith('2025-'):
                date_str = line.split()[0]
                dates.append(date_str)

        expected = ['2025-01-01', '2025-01-03', '2025-01-04', '2025-01-05']
        assert dates == expected, f"Expected dates {expected}, got {dates}"


def test_preamble_no_blank_line_before_transaction():
    """Test that no blank line is added between preamble and first transaction if input doesn't have one."""
    with setup_merge_test('preamble_no_gap') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge failed: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        expected_comments = [
            # Preamble should be preserved
            '; Comment line 1',
            '; Comment line 2'
        ]

        # All transactions should be present
        expected_transactions = [
            '2025-01-01 Transaction A',
            '2025-01-02 Transaction B (ours)',
            '2025-01-03 Transaction C (theirs)',
        ]
        for expected_transaction in expected_comments + expected_transactions:
            assert expected_transaction in content, f"Missing '{expected_transaction}' line"

        # CRITICAL: No blank line should be added between preamble and first transaction
        # The input file has the comment directly followed by the transaction
        lines = content.split('\n')

        # Find the last comment line and first transaction line
        comment_2_idx = next(i for i, line in enumerate(lines) if line == '; Comment line 2')
        transaction_a_idx = next(i for i, line in enumerate(lines) if 'Transaction A' in line)

        # They should be directly adjacent (no blank line between)
        assert transaction_a_idx == comment_2_idx + 1, \
            f"Expected no blank line between preamble and first transaction, but found {transaction_a_idx - comment_2_idx - 1} blank lines"
