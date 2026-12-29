include dutchman/dutchman.mk
PROJECTS := prj/*
DEFAULT_PROJECT := tpg_vdma

# Using a board, through labgrid. See "Running on a board" in README.md.
BOARD := board/zybo.yaml
BOARD_PYTHON := .venv/bin/python
board_project = $(or $(PROJECT),$(DEFAULT_PROJECT))

# As in dutchman.mk, a value from the shell's environment does not count.
board_option = $(if $(filter undefined environment%,$(origin $(1))),,$(if $($(1)),$(2) '$(subst ','\'',$($(1)))'))
board_flag = $(if $(filter undefined environment%,$(origin $(1))),,$(filter-out 0,$($(1))))

.PHONY: hw-setup hw-test
hw-setup:
	$(PYTHON) -m venv .venv
	$(BOARD_PYTHON) -m pip install --quiet -r board/requirements.txt

# Checks the console output, or hands the console to you with INTERACTIVE=1.
hw-test: $(BOARD_PYTHON)
	$(if $(call board_flag,DEBUG),$(if $(call board_flag,INTERACTIVE),,$(error DEBUG=1 needs INTERACTIVE=1)))
	@$(BOARD_PYTHON) $(if $(call board_flag,INTERACTIVE),$(board_interactive),$(board_check)) \
		$(call board_option,BUILD_DIR,--build-dir)

board_interactive = board/board.py --project '$(board_project)' $(call board_option,APP,--app) \
	$(call board_option,BOARD,--board) $(if $(call board_flag,DEBUG),--debug)
board_check = -m pytest 'tests/hw/test_$(board_project).py' $(call board_option,APP,-k) \
	$(call board_option,BOARD,--lg-env)

$(BOARD_PYTHON):
	@echo "error: labgrid is not installed. Run 'make hw-setup' first." >&2; exit 1
