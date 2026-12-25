/* SPDX-License-Identifier: MIT */
/* Linked into the phone's test programs: where one died, on its own standard output (autorun.out), as no crash report is kept. */
#include <dlfcn.h>
#include <execinfo.h>
#include <mach-o/dyld.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ucontext.h>
#include <unistd.h>

static void
where(const char *what, uintptr_t pc)
{
   Dl_info i;
   memset(&i, 0, sizeof(i));
   if (dladdr((void *)pc, &i) && i.dli_fbase)
      printf("crash: %s 0x%lx = %s + 0x%lx (%s + 0x%lx)\n", what, (unsigned long)pc, i.dli_fname,
             (unsigned long)(pc - (uintptr_t)i.dli_fbase), i.dli_sname ? i.dli_sname : "?",
             i.dli_saddr ? (unsigned long)(pc - (uintptr_t)i.dli_saddr) : 0ul);
   else
      printf("crash: %s 0x%lx in no image\n", what, (unsigned long)pc);
}

static void
died(int sig, siginfo_t *info, void *context)
{
   signal(sig, SIG_DFL);
   alarm(5); /* what follows is not safe in a handler: it may hang */
   const ucontext_t *u = context;
   printf("crash: signal %d code %d address %p\n", sig, info->si_code, info->si_addr);
   where("pc", (uintptr_t)u->uc_mcontext->__ss.__pc);
   where("lr", (uintptr_t)u->uc_mcontext->__ss.__lr);
   for (int i = 0; i < 29; i++)
      printf("%sx%d %llx", i % 6 ? " " : "\ncrash: ", i, (unsigned long long)u->uc_mcontext->__ss.__x[i]);
   printf("\n");
   fflush(stdout);
   const uintptr_t *fp = (const uintptr_t *)(uintptr_t)u->uc_mcontext->__ss.__fp;
   for (int i = 0; i < 24 && fp && !((uintptr_t)fp & 7); i++) {
      if (!fp[1])
         break;
      where("from", fp[1] & 0x7fffffffffull);
      fflush(stdout);
      if (fp[0] <= (uintptr_t)fp)
         break;
      fp = (const uintptr_t *)fp[0];
   }
   printf("crash: %u images; the last:\n", _dyld_image_count());
   for (uint32_t i = _dyld_image_count() > 6 ? _dyld_image_count() - 6 : 0; i < _dyld_image_count(); i++)
      printf("crash:   %s\n", _dyld_get_image_name(i));
   fflush(stdout);
   _exit(128 + sig);
}

__attribute__((constructor)) static void
watch(void)
{
   static char stack[65536];
   const stack_t s = {.ss_sp = stack, .ss_size = sizeof(stack)};
   sigaltstack(&s, NULL);
   struct sigaction a;
   memset(&a, 0, sizeof(a));
   a.sa_sigaction = died;
   a.sa_flags = SA_SIGINFO | SA_ONSTACK;
   const int sigs[] = {SIGSEGV, SIGBUS, SIGILL, SIGTRAP, SIGABRT};
   for (unsigned i = 0; i < sizeof(sigs) / sizeof(sigs[0]); i++)
      sigaction(sigs[i], &a, NULL);
}
