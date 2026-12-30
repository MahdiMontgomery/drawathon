PYTHON ?= python3

.DEFAULT_GOAL := help
.PHONY: help build lint test local deploy play clean

help: ## List these commands
	@awk 'BEGIN {FS = ":.*## "} /^[a-z-]+:.*## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

build: ## Build the CloudFormation template into build/
	$(PYTHON) scripts/build.py

lint: ## Check the prompt decks for format mistakes
	$(PYTHON) scripts/check_groups.py

test: ## Run the tests (no AWS account or network needed)
	$(PYTHON) tests/test_match.py
	$(PYTHON) tests/test_keepsakes.py
	$(PYTHON) tests/test_providers.py
	node tests/test_comedy.cjs
	$(PYTHON) experiments/fastwords/test.py

local: ## Play on this computer, with nothing deployed
	$(PYTHON) scripts/play-local.command

deploy: ## Create or update the AWS stack
	./scripts/deploy.command

play: ## Open your host link for the deployed game (macOS)
	./scripts/play.command

clean: ## Remove build products
	rm -rf build
