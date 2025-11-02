from conftest import setup_merge_test, run_merge


def test_beancount_freeform_comments():
    """Test how freeform comments (org-mode style) are handled in beancount files."""
    with setup_merge_test('beancount_freeform') as setup:
        result = run_merge(setup)
        assert result.returncode == 0, f"Merge returned non-zero exit code: {result.returncode}\nstderr: {result.stderr}"

        with open(setup.ours_file, 'r') as f:
            content = f.read()

        # Check that all transactions are present
        expected_transaction_order = [
            'Opening Balance',
            'Supermarket',
            'Public Transport',  # 02-10 comes before 02-20
            'Restaurant'
        ]
        for expected_transaction in expected_transaction_order:
            assert expected_transaction in content, f"Missing '{expected_transaction}' transaction"

        # Check that freeform comments are preserved
        assert '* Expenses Section' in content, "Missing '* Expenses Section' freeform heading"
        assert 'Some freeform notes between transactions' in content, "Missing freeform notes"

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
            f"Expected {expected_transaction_order}, got {transaction_descriptions}"

        # Verify freeform comments behavior:
        # 1. Preamble freeform headings should be preserved before first transaction
        # 2. Inter-transaction freeform text should be preserved between transactions

        # Find positions of key elements
        preamble_heading_pos = content.find('* Expenses Section')
        opening_balance_pos = content.find('"Opening Balance"')
        freeform_notes_pos = content.find('Some freeform notes between transactions')
        supermarket_pos = content.find('"Supermarket"')
        another_heading_pos = content.find('* Another section heading')
        public_transport_pos = content.find('"Public Transport"')
        ours_comment_pos = content.find('*** New transaction added by ours')
        restaurant_pos = content.find('"Restaurant"')

        # Verify freeform heading is in preamble (before first transaction)
        assert preamble_heading_pos != -1, "Preamble heading not found"
        assert preamble_heading_pos < opening_balance_pos, \
            "Preamble heading should come before first transaction"

        # Verify inter-transaction freeform comments are preserved
        # They appear between transactions in the output
        assert freeform_notes_pos != -1, "Freeform notes not found"
        assert opening_balance_pos < freeform_notes_pos < supermarket_pos, \
            "Freeform notes should appear between Opening Balance and Supermarket"

        assert another_heading_pos != -1, "Another heading not found"
        assert supermarket_pos < another_heading_pos < public_transport_pos, \
            "Section heading should appear between Supermarket and Public Transport"

        assert ours_comment_pos != -1, "Ours comment not found"
        assert public_transport_pos < ours_comment_pos < restaurant_pos, \
            "Ours comment should appear between Public Transport and Restaurant"
