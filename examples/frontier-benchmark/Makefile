ifeq ($(strip $(DEVKITARM)),)
$(error Install devkitARM and set DEVKITARM)
endif
ifeq ($(strip $(DEVKITPRO)),)
$(error Set DEVKITPRO)
endif
CC := $(DEVKITARM)/bin/arm-none-eabi-gcc
ARCH := -march=armv6k -mtune=mpcore -mfloat-abi=hard -mtp=soft
CFLAGS := $(ARCH) -D__3DS__ -std=c99 -O2 -g -Wall -Wextra -Werror -I$(DEVKITPRO)/libctru/include
LDFLAGS := $(ARCH) -specs=3dsx.specs -L$(DEVKITPRO)/libctru/lib
.PHONY: all clean
all: frontier.3dsx
frontier.elf: main.c generated.c
	$(CC) $(CFLAGS) $^ $(LDFLAGS) -lctru -lm -o $@
frontier.3dsx: frontier.elf
	3dsxtool $< $@
clean:
	rm -f frontier.elf frontier.3dsx
