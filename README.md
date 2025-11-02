# ledger-merge-driver

A Git merge driver for [Ledger][0] and [Beancount][1] plain text accounting files. This tool helps merge ledger files by combining transactions in chronological order.

## Features

* **Three-way merge**: Keeps your changes, adds new changes from the other branch
* **Chronological merging**: Automatically merges transactions by date, ensuring proper ordering
* **Format compatibility**: Supports both Ledger and Beancount file formats
* **Lossless**: Never loses any transactions or entries
* **Format preserving**: Strives to maintain the exact formatting, spacing, comments and account definitions of your files
* **Multiple date formats**: Supports YYYY/MM/DD, YYYY-MM-DD date formats

## Installation

### Recommended: Using pipx

[pipx](https://pipx.pypa.io/) is the recommended way to install Python CLI tools. It installs the tool in an isolated environment:

    pipx install git+https://github.com/andrewshadura/ledger-merge-driver.git

### Alternative: Using uv

[uv](https://github.com/astral-sh/uv) is a fast Python package installer:

    uv tool install git+https://github.com/andrewshadura/ledger-merge-driver.git

### Using pip

You can also install directly with pip:

    pip install git+https://github.com/andrewshadura/ledger-merge-driver.git

### Development installation

For development, clone and install in editable mode:

    git clone https://github.com/andrewshadura/ledger-merge-driver.git
    cd ledger-merge-driver
    pip install -e ".[dev]"

## Configuration

### Per-repository configuration

To use the merge driver in a specific repository:

1. Edit your `.git/config` file:

       git config merge.ledger.driver "ledger-merge-driver %O %A %B"

2. Create or edit `.gitattributes` in your repository:

       *.ledger merge=ledger
       *.journal merge=ledger
       *.beancount merge=ledger

### Global configuration

To use the merge driver for all your repositories:

1. Add to your global Git config:

       git config --global merge.ledger.driver "ledger-merge-driver %O %A %B"

2. Create or edit `~/.config/git/attributes`:

       *.ledger merge=ledger
       *.journal merge=ledger
       *.beancount merge=ledger

## Usage

Once configured, the merge driver will automatically be used when Git needs to merge ledger files. It works seamlessly during:
- `git merge`
- `git pull`
- `git rebase`
- `git cherry-pick`

The merge driver handles conflicts automatically by merging transactions chronologically while preserving your formatting preferences.

## How it works

The merge driver implements a three-way merge:

1. Parse all three versions (base, ours, theirs) by detecting date patterns (YYYY/MM/DD or YYYY-MM-DD)
2. Extract each transaction along with its date and spacing
3. Merge using three-way algorithm:
   - Keep all transactions from your branch (ours)
   - Add transactions from their branch that are NOT in base (new additions)
   - Respect deletions in your branch
4. Sort chronologically by date (then by original line number for stability)
5. Preserve spacing exactly as in input files (blank lines between transactions, preamble formatting)
6. Write the merged result with your preamble (comments, account definitions)

## Example

Given three versions of a ledger file:

**Base:**
```ledger
2025-01-15 Opening balance
    Assets:Current      €1000.00
    Equity:Opening

2025-02-01 Supermarket
    Expenses:Groceries    €45.20
    Assets:Current
```

**Yours (added Restaurant on 2025-02-20):**
```ledger
2025-01-15 Opening balance
    Assets:Current      €1000.00
    Equity:Opening

2025-02-01 Supermarket
    Expenses:Groceries    €45.20
    Assets:Current

2025-02-20 Restaurant
    Expenses:Dining       €28.50
    Assets:Current
```

**Theirs (added Public Transport on 2025-02-25):**
```ledger
2025-01-15 Opening balance
    Assets:Current      €1000.00
    Equity:Opening

2025-02-01 Supermarket
    Expenses:Groceries    €45.20
    Assets:Current

2025-02-25 Public Transport
    Expenses:Transport    €35.00
    Assets:Current
```

**Merged result:**
```ledger
2025-01-15 Opening balance
    Assets:Current      €1000.00
    Equity:Opening

2025-02-01 Supermarket
    Expenses:Groceries    €45.20
    Assets:Current

2025-02-20 Restaurant
    Expenses:Dining       €28.50
    Assets:Current

2025-02-25 Public Transport
    Expenses:Transport    €35.00
    Assets:Current
```

## Development

### Running tests

The project uses pytest for testing:

    # Install development dependencies
    pip install -e ".[dev]"

    # Run tests
    pytest -v

## License

This project is licensed under the Apache License 2.0. See the LICENSE file for details.

[0]: https://www.ledger-cli.org/
[1]: https://beancount.github.io/

