from conftest import setup_merge_test, run_merge


def test_beancount_format():
    """Test that beancount format files can be merged correctly."""
    with setup_merge_test('beancount_test') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge returned non-zero exit code: {result.returncode}\nstderr: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # All directives should be present
        assert 'open Assets:Current' in content, "Missing 'open Assets:Current' directive"
        assert 'open Equity:Opening' in content, "Missing 'open Equity:Opening' directive"
        assert 'open Expenses:Groceries' in content, "Missing 'open Expenses:Groceries' directive"

        # All transactions should be present
        expected_transaction_order = [
            'Opening Balance',
            'Supermarket',
            'Public Transport',  # 02-10 comes before 02-20
            'Restaurant'
        ]
        for expected_transaction in expected_transaction_order:
            assert expected_transaction in content, f"Missing '{expected_transaction}' transaction"

        # Verify chronological order
        lines = content.split('\n')
        transaction_descriptions = []
        for line in lines:
            if ' * "' in line:  # Beancount transaction flag
                # Extract description
                start = line.index('"') + 1
                end = line.rindex('"')
                transaction_descriptions.append(line[start:end])

        assert transaction_descriptions == expected_transaction_order, \
            f"Expected {expected_order}, got {transaction_descriptions}"
