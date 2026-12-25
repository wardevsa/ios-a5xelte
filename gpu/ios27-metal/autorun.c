/* SPDX-License-Identifier: MIT */
/*
 * autorun: what the iOS 27 root's launchd starts from /private/var/herolte at every boot, as root, its output in autorun.out
 * there. This one tries Metal on the T880 once the interface has had time to come up: each program below in turn, never two
 * at a time, stopped at its limit. The first that hangs ends the run (the GPU may be left busy). Only once a package: the
 * mark beside it is removed by whoever wants another run.
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define D "/private/var/herolte/"
extern char **environ;

/* 0: it ended with status 0; 1: it ended otherwise; 2: stopped at its limit */
static int
run(const char *const argv[], unsigned limit)
{
   pid_t pid;
   char line[256] = "";
   for (int i = 0; argv[i]; i++) {
      strlcat(line, " ", sizeof(line));
      strlcat(line, argv[i], sizeof(line));
   }
   printf("autorun: ==%s\n", line);
   fflush(stdout);
   const time_t t0 = time(NULL);
   int r = posix_spawn(&pid, argv[0], NULL, NULL, (char *const *)argv, environ), status = 0;
   if (r) {
      printf("autorun: not started: %s\n", strerror(r));
      return 1;
   }
   while (waitpid(pid, &status, WNOHANG) == 0) {
      if ((unsigned)(time(NULL) - t0) >= limit) {
         kill(pid, SIGKILL);
         for (int i = 0; i < 50 && waitpid(pid, &status, WNOHANG) == 0; i++)
            usleep(100000);
         printf("autorun: STOPPED after %u s\n", limit);
         fflush(stdout);
         return 2;
      }
      usleep(100000);
   }
   if (WIFSIGNALED(status))
      printf("autorun: signal %d", WTERMSIG(status));
   else
      printf("autorun: exit %d", WEXITSTATUS(status));
   printf(" in %ld s\n", (long)(time(NULL) - t0));
   fflush(stdout);
   return status != 0;
}

int
main(void)
{
   const int mark = open(D "metal-test.done", O_WRONLY | O_CREAT | O_EXCL, 0644);
   if (mark < 0) {
      printf("autorun: done before (%s)\n", strerror(errno));
      return 0;
   }
   close(mark);
   printf("autorun: Metal on the T880, in 90 s\n");
   fflush(stdout);
   sleep(90);
   static const char *const steps[][10] = {
      {D "mmtest", "device"},
      {D "mmtest", "probe"},
      {D "mmtest", "clear", "256", "128", "0.25", "0.5", "0.75", "1"},
      {D "mmtest", "--builtin", "triangle", "256", "128"},
      {D "mmtest", "triangle", "256", "128"},
      {D "mmtest", "--m2", "triangle", "256", "128"},
      {D "mmtest", "--target", "texture", "triangle", "750", "1334"},
      {D "mmtest", "features", "256", "128"},
      {D "mtl27test", "--direct", "--shaders", "8"},
   };
   unsigned failed = 0;
   const unsigned n = sizeof(steps) / sizeof(steps[0]);
   for (unsigned i = 0; i < n; i++) {
      const int r = run(steps[i], 60);
      failed += r != 0;
      if (r == 2) {
         printf("autorun: the rest is left out\n");
         break;
      }
   }
   printf("autorun: %u of %u failed\n", failed, n);
   return 0;
}
