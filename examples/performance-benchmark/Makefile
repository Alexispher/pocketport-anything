ifeq ($(strip $(DEVKITARM)),)
$(error Install devkitARM and set DEVKITARM)
endif
ifeq ($(strip $(DEVKITPRO)),)
$(error Set DEVKITPRO)
endif
CC := $(DEVKITARM)/bin/arm-none-eabi-gcc
ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CORE := ../../runtime/core
CFLAGS := $(ARCH) -D__3DS__ -std=c99 -O2 -g -Wall -Wextra -Werror -I$(DEVKITPRO)/libctru/include -I$(CORE) -I../../runtime/3ds
LDFLAGS := $(ARCH) -specs=3dsx.specs -L$(DEVKITPRO)/libctru/lib
.PHONY: all clean
all: performance.3dsx
performance.elf: main.c $(CORE)/pp_perf.c $(CORE)/pp_visibility.c $(CORE)/pp_world.c $(CORE)/pp_scene_gate.c $(CORE)/pp_telemetry.c $(CORE)/pp_arena.c $(CORE)/pp_jobs.c ../../runtime/3ds/pp_worker.c
	$(CC) $(CFLAGS) $^ $(LDFLAGS) -lctru -lm -o $@
performance.3dsx: performance.elf
	3dsxtool $< $@
clean:
	rm -f performance.elf performance.3dsx
