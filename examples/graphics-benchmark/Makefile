ifeq ($(strip $(DEVKITARM)),)
$(error Install devkitARM and set DEVKITARM)
endif
ifeq ($(strip $(DEVKITPRO)),)
$(error Set DEVKITPRO)
endif
CC := $(DEVKITARM)/bin/arm-none-eabi-gcc
ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CORE := ../../runtime/core
NATIVE := ../../runtime/3ds
CFLAGS := $(ARCH) -D__3DS__ -std=c99 -O2 -Wall -Wextra -Werror -I$(CORE) -I$(NATIVE) -I$(DEVKITPRO)/libctru/include -I$(DEVKITPRO)/portlibs/3ds/include
LDFLAGS := $(ARCH) -specs=3dsx.specs -L$(DEVKITPRO)/libctru/lib -L$(DEVKITPRO)/portlibs/3ds/lib
.PHONY: all clean
all: graphics.3dsx
shader.shbin: vertex.v.pica
	picasso -o $@ $<
shader.c: shader.shbin
	python3 ../../scripts/embed_shbin.py $< $@
graphics.elf: main.c shader.c $(CORE)/pp_render_batch.c $(CORE)/pp_input.c $(CORE)/pp_hud.c $(NATIVE)/pp_pica.c $(NATIVE)/pp_input_3ds.c
	$(CC) $(CFLAGS) $^ $(LDFLAGS) -lcitro2d -lcitro3d -lctru -lm -o $@
graphics.3dsx: graphics.elf
	3dsxtool $< $@
clean:
	rm -f graphics.elf graphics.3dsx shader.c shader.shbin
