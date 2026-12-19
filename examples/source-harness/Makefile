ifeq ($(strip $(DEVKITARM)),)
$(error Install devkitARM and set DEVKITARM)
endif
ifeq ($(strip $(DEVKITPRO)),)
$(error Set DEVKITPRO)
endif
CC := $(DEVKITARM)/bin/arm-none-eabi-gcc
ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
ROOT := ../..
CFLAGS := $(ARCH) -D__3DS__ -std=c99 -O2 -Wall -Wextra -Werror -Igenerated -Ibuild -I$(ROOT)/runtime/ui -I$(ROOT)/runtime/platform -I$(DEVKITPRO)/portlibs/3ds/include -I$(DEVKITPRO)/libctru/include
LDFLAGS := $(ARCH) -specs=3dsx.specs -L$(DEVKITPRO)/libctru/lib -L$(DEVKITPRO)/portlibs/3ds/lib
.PHONY: all clean
all: source-harness.3dsx
build/pp_display_profile_generated.h: display-profile.json $(ROOT)/pocketport/screens.py
	mkdir -p build
	PYTHONPATH=$(ROOT) python3 -m pocketport.screens $< --header $@
source-harness.elf: source/main.c source/harness.c generated/score.c $(ROOT)/runtime/ui/pp_ui.c $(ROOT)/runtime/platform/pp_display_3ds.c build/pp_display_profile_generated.h
	$(CC) $(CFLAGS) $(filter %.c,$^) $(LDFLAGS) -lcitro2d -lcitro3d -lctru -lm -o $@
source-harness.3dsx: source-harness.elf
	$(DEVKITPRO)/tools/bin/3dsxtool $< $@
clean:
	rm -rf build source-harness.elf source-harness.3dsx
