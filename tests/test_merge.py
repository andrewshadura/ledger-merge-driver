from conftest import setup_merge_test, run_merge


def test_basic_merge():
    """Test basic chronological merge of transactions."""
    with setup_merge_test('basic_merge') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge returned non-zero exit code: {result.returncode}\nstderr: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()
        
        # Verify chronological order
        lines = content.split('\n')
        dates = []
        for line in lines:
            if line.startswith('2025-'):
                date_str = line.split()[0]
                dates.append(date_str)

        expected_dates = ['2025-01-15', '2025-02-01', '2025-02-20', '2025-02-25']
        assert dates == expected_dates, f"Expected dates {expected_dates}, got {dates}"

        # Verify all transactions are present
        assert '2025-02-20 Restaurant' in content, "Missing 'Restaurant' transaction from ours"
        assert '2025-02-25 Public Transport' in content, "Missing 'Public Transport' transaction from theirs"


def test_preamble_preservation():
    """Test that preamble (comments, account definitions) is preserved."""
    with setup_merge_test('preamble') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge returned non-zero exit code: {result.returncode}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()
        
        # Should preserve ours preamble
        assert '; Our comment' in content, "Preamble from 'ours' not preserved"
        assert 'account Expenses:Dining' in content, "Account definition from 'ours' not preserved"

        # Should include new transaction from theirs
        assert '2025-01-20 Grocery Shopping' in content, "New transaction from 'theirs' not included"


def test_different_date_formats():
    """Test handling of different date formats."""
    with setup_merge_test('date_format') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge returned non-zero exit code: {result.returncode}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()
        
        # Both transactions should be present
        assert 'Coffee Shop' in content, "Missing Coffee Shop transaction"
        assert 'Monthly Travel Pass' in content, "Missing Monthly Travel Pass transaction"
