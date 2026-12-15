#ifndef PP_PSX_BUS_H
#define PP_PSX_BUS_H
#include <stdint.h>
#include <stddef.h>
#define PP_PSX_RAM_BYTES (2u*1024u*1024u)
#define PP_PSX_SCRATCH_BYTES 1024u
/* Fixed retail 2 MiB RAM configuration; no timing, cache or DMA emulation.
 * MMIO callbacks receive physical address, width and data; 0 = unsupported.
 * Callbacks must not have side effects on failure. */
typedef int (*PPPsxRead)(void *, uint32_t, unsigned, uint32_t *);
typedef int (*PPPsxWrite)(void *, uint32_t, unsigned, uint32_t);
typedef struct {
    uint8_t *ram, *scratch;
    PPPsxRead read_io;
    PPPsxWrite write_io;
    void *context;
} PPPsxBus;
int pp_psx_read(PPPsxBus *bus, uint32_t addr, unsigned width, uint32_t *value);
int pp_psx_write(PPPsxBus *bus, uint32_t addr, unsigned width, uint32_t value);
#endif
