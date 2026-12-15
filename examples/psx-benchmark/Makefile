# Build the owned synthetic benchmark, not a commercial game.
ifeq ($(strip $(DEVKITARM)),)
$(error Install devkitARM and set DEVKITARM)
endif
ifeq ($(strip $(DEVKITPRO)),)
$(error Set DEVKITPRO to the SDK root)
endif
ROOT := ../..
CORE := $(ROOT)/runtime/core
PICA := $(ROOT)/runtime/3ds
CC := $(DEVKITARM)/bin/arm-none-eabi-gcc
ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CFLAGS := $(ARCH) -D__3DS__ -std=c99 -O2 -g -Wall -Wextra -Werror -I$(CORE) -I$(DEVKITPRO)/libctru/include -I$(DEVKITPRO)/portlibs/3ds/include
LDFLAGS := $(ARCH) -specs=3dsx.specs -L$(DEVKITPRO)/libctru/lib -L$(DEVKITPRO)/portlibs/3ds/lib
.PHONY: all clean
all: benchmark.3dsx
benchmark.elf: main.c generated.c $(CORE)/pp_psx_bus.c $(CORE)/pp_psx_texture.c $(CORE)/pp_psx_gpu.c $(CORE)/pp_draw.c $(PICA)/pp_pica.c
	$(CC) $(CFLAGS) $^ $(LDFLAGS) -lcitro3d -lctru -lm -o $@
benchmark.3dsx: benchmark.elf
	3dsxtool $< $@
clean:
	rm -f benchmark.elf benchmark.3dsx
