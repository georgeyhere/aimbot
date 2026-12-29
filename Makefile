include dutchman/dutchman.mk
PROJECTS := prj/*
DEFAULT_PROJECT := tpg_vdma

# Using a board, through labgrid. See "Running on a board" in README.md.
BOARD := board/zybo.yaml
BOARD_PYTHON := .venv/bin/python
board_project = $(or $(PROJECT),$(DEFAULT_PROJECT))

# As in dutchman.mk, a value from the shell's environment does not count.
board_option = $(if $(filter undefined environment%,$(origin $(1))),,$(if $($(1)),$(2) '$(subst ','\'',$($(1)))'))

.PHONY: hw-setup hw-run hw-debug hw-test
hw-setup:
	$(PYTHON) -m venv .venv
	$(BOARD_PYTHON) -m pip install --quiet -r board/requirements.txt

hw-run hw-debug: $(BOARD_PYTHON)
	@$(BOARD_PYTHON) board/board.py $(@:hw-%=%) $(call board_option,BOARD,--board) --project '$(board_project)' \
		$(call board_option,APP,--app) $(call board_option,BUILD_DIR,--build-dir)

hw-test: $(BOARD_PYTHON)
	@$(BOARD_PYTHON) -m pytest $(call board_option,BOARD,--lg-env) $(call board_option,BUILD_DIR,--build-dir) \
		'tests/hw/test_$(board_project).py'

$(BOARD_PYTHON):
	@echo "error: labgrid is not installed. Run 'make hw-setup' first." >&2; exit 1
