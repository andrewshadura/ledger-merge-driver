# Generate expected merge outputs for test fixtures
#
# IMPORTANT: When you modify test fixtures, you MUST run this Makefile to
# regenerate the expected outputs and commit them with your changes:
#
#   cd tests/fixtures
#   make
#   git add *expected*
#   git commit -m "Update test fixtures and expected outputs"
#
# The expected outputs are NOT used for test verification (the tests run the
# merge driver themselves), but they are useful for:
# * Manual inspection of merge results
# * Debugging when tests fail
# * Documentation of expected behavior
# * Reviewing changes in pull requests

MERGE_DRIVER = ../../ledger-merge-driver

EXPECTED_OUTPUTS := $(patsubst %_base.ledger, %_expected.ledger, $(wildcard *_base.ledger))

all: $(EXPECTED_OUTPUTS)

%_expected.ledger: %_base.ledger %_ours.ledger %_theirs.ledger
	$(MERGE_DRIVER) $*_base.ledger $*_ours.ledger $*_theirs.ledger $@

clean:
	rm -f $(EXPECTED_OUTPUTS)
