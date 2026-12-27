include dutchman/dutchman.mk
DUTCHMAN_PROJECTS := prj/*

#####################
# Vitis Misc Tasks  #
#####################
vitis_setup:
	@for d in $(shell find prj -mindepth 2 -maxdepth 2 -type d -name vitis); do \
		prj_name=$$(basename $$(dirname $$d)); \
		echo "Sanitizing Vitis project: $$prj_name"; \
		python3 $(WORKROOT)/scripts/utility/sanitize_absolute_paths.py $$prj_name setup; \
	done

vitis_clean:
	@for d in $(shell find prj -mindepth 2 -maxdepth 2 -type d -name vitis); do \
		prj_name=$$(basename $$(dirname $$d)); \
		echo "Sanitizing Vitis project: $$prj_name"; \
		python3 $(WORKROOT)/scripts/utility/sanitize_absolute_paths.py $$prj_name sanitize; \
	done

vitis_init:
	vitis -s $(WORKROOT)/scripts/vitis/vitis_init.py --prj $(PROJECT)

vitis_build:
	scripts/vitis/build_app.sh $(PROJECT) $(APP)

vitis: vitis_init vitis_build
