/* SPDX-License-Identifier: MIT
 * Panfrost's disk cache names itself by the library's ELF build id (util/build_id.h, which has nothing on Mach-O). Here: the
 * LC_UUID of the library the address is in, as the first 16 of the 20 bytes. No UUID: zeros. */
#ifndef HERO_BUILD_ID_H
#define HERO_BUILD_ID_H
#include <dlfcn.h>
#include <mach-o/loader.h>
#include <stdint.h>
#include <string.h>

struct build_id_note;

static inline const struct build_id_note *
build_id_find_nhdr_for_addr(const void *addr)
{
   static uint8_t id[20];
   Dl_info info;

   if (dladdr(addr, &info) && info.dli_fbase) {
      const struct mach_header_64 *mh = info.dli_fbase;
      const struct load_command *lc = (const void *)(mh + 1);

      for (uint32_t i = 0; mh->magic == MH_MAGIC_64 && i < mh->ncmds; i++) {
         if (lc->cmd == LC_UUID)
            memcpy(id, ((const struct uuid_command *)lc)->uuid, 16);
         lc = (const void *)((const char *)lc + lc->cmdsize);
      }
   }
   return (const struct build_id_note *)id;
}

static inline const uint8_t *
build_id_data(const struct build_id_note *note)
{
   return (const uint8_t *)note;
}
#endif
