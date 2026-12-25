/* SPDX-License-Identifier: MIT */
/*
 * autorun: what the iOS 27 root's launchd starts from /private/var/herolte at every boot, as root, its output in autorun.out
 * there. This one tries Metal on the T880 once the interface has had time to come up: each program below in turn, never two
 * at a time, stopped at its limit. When iOS's own Metal draws right it puts the interface on it (state/metal, which
 * sbca-metal.py's s.dylib and the plug-in read), starts backboardd again and looks on for four minutes: a compositor that
 * keeps dying goes back to OpenGL ES. Only once a package: the mark beside it is removed by whoever wants another run.
 */
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <string.h>
#include <dirent.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define D "/private/var/herolte/"
#define STATE D "state/"
#define PLUGIN "/System/Library/Extensions/StarbiteMetal.bundle"
extern char **environ;
extern int proc_listallpids(void *buffer, int size);
extern int proc_name(int pid, void *buffer, uint32_t size);

static pid_t
find(const char *name)
{
   static pid_t pids[4096];
   char n[64];
   const int count = proc_listallpids(pids, sizeof(pids));
   for (int i = 0; i < count; i++)
      if (proc_name(pids[i], n, sizeof(n)) > 0 && !strcmp(n, name))
         return pids[i];
   return 0;
}

static unsigned
files_in(const char *path)
{
   unsigned n = 0;
   DIR *d = opendir(path);
   if (!d)
      return 0;
   for (struct dirent *e; (e = readdir(d));)
      n += e->d_name[0] != '.';
   closedir(d);
   return n;
}

/* the compositor (user 501) reads and writes the compiled shaders: the package's are root's */
static void
give(const char *path)
{
   char p[600];
   DIR *d = opendir(path);
   if (!d)
      return;
   for (struct dirent *e; (e = readdir(d));) {
      if (e->d_name[0] == '.')
         continue;
      snprintf(p, sizeof(p), "%s/%s", path, e->d_name);
      lchown(p, 501, 501);
   }
   closedir(d);
   chown(path, 501, 501);
}

/* what the compositor needs; 0 when all of it is there */
static int
prepare(void)
{
   char to[256];
   mkdir(STATE, 0777);
   chmod(STATE, 0777); /* (past the umask) */
   mkdir(D "m2v-cache", 0777);
   chmod(D "m2v-cache", 0777);
   mkdir(D "m2v-cache/u501", 0700);
   mkdir(D "m2v-cache/u501/mali-metal", 0755);
   give(D "m2v-cache/u501/mali-metal");
   chown(D "m2v-cache/u501", 501, 501);
   const int log = open(STATE "mtl2.log", O_WRONLY | O_CREAT | O_TRUNC, 0666);
   if (log >= 0) {
      fchmod(log, 0666);
      close(log);
   }
   /* where Metal looks for the plug-in the kernel names: only a link of ours, never in the place of anything */
   const ssize_t n = readlink(PLUGIN, to, sizeof(to) - 1);
   if (n < 0 && errno == ENOENT && symlink(D "StarbiteMetal.bundle", PLUGIN) != 0)
      printf("autorun: %s: %s\n", PLUGIN, strerror(errno));
   const int ok = access(PLUGIN "/StarbiteMetal", R_OK) == 0 && access(STATE, W_OK) == 0;
   printf("autorun: plug-in %s, %u shaders in the cache\n", ok ? "in its place" : "NOT in its place", files_in(D "m2v-cache/u501/mali-metal"));
   fflush(stdout);
   return !ok;
}

static void
interface_on_metal(void)
{
   const int fd = open(STATE "metal", O_WRONLY | O_CREAT, 0666);
   if (fd < 0) {
      printf("autorun: state/metal: %s\n", strerror(errno));
      return;
   }
   fchmod(fd, 0666);
   close(fd);
   unlink(STATE "starts");
   pid_t was = find("backboardd");
   printf("autorun: the interface over Metal: backboardd %d starts again: %s\n", was, was > 0 && kill(was, SIGKILL) == 0 ? "yes" : strerror(errno));
   fflush(stdout);
   unsigned deaths = 0;
   for (unsigned s = 5; s <= 240; s += 5) {
      sleep(5);
      const pid_t now = find("backboardd");
      if (now > 0 && now != was) {
         printf("autorun: %u s: backboardd is %d, SpringBoard %d\n", s, now, find("SpringBoard"));
         deaths++; /* (the first is ours) */
         was = now;
      }
      if (s % 30 == 0)
         printf("autorun: %u s: backboardd %d, SpringBoard %d, %u shaders in the cache\n", s, now, find("SpringBoard"), files_in(D "m2v-cache/u501/mali-metal"));
      fflush(stdout);
      if (deaths > 6 || access(STATE "metal", F_OK) != 0) {
         unlink(STATE "metal");
         printf("autorun: it does not stay up: OpenGL ES again\n");
         if (deaths > 6 && now > 0)
            kill(now, SIGKILL);
         return;
      }
   }
   printf("autorun: the interface has run over Metal, %u starts\n", deaths);
}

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
   const int mark = open(D "metal-test-3.done", O_WRONLY | O_CREAT | O_EXCL, 0644);
   if (mark < 0) {
      printf("autorun: done before (%s)\n", strerror(errno));
      return 0;
   }
   close(mark);
   printf("autorun: Metal on the T880, third package, in 60 s\n");
   fflush(stdout);
   const int ready = prepare() == 0;
   sleep(60);
   /* the last two decide: iOS's Metal by hand, and as every program asks for it. The second also tries queued jobs. */
   static const char *const steps[][10] = {
      {D "mmtest", "features", "256", "128"},
      {D "mmtest", "--target", "texture", "triangle", "750", "1334"},
      {D "mtl27test", "--direct", "--shaders", "8"},
      {D "mtl27test", "--shaders", "8"},
   };
   unsigned failed = 0;
   int last = 1, hung = 0;
   const unsigned n = sizeof(steps) / sizeof(steps[0]);
   for (unsigned i = 0; i < n && !hung; i++) {
      if (i == 1)
         setenv("HERO_ASYNC", "1", 1);
      else
         unsetenv("HERO_ASYNC");
      last = run(steps[i], 90);
      failed += last != 0;
      hung = last == 2;
   }
   printf("autorun: %u of %u failed%s\n", failed, n, hung ? "; the rest is left out" : "");
   fflush(stdout);
   if (ready && !last)
      interface_on_metal();
   else
      printf("autorun: the interface stays on OpenGL ES\n");
   return 0;
}
