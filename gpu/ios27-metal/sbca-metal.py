#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""sbca-metal.py SBCA.c OUT.c : Scion's CoreAnimation hook for the Galaxy S7's drop zone. The renderer is chosen by a file:
/private/var/herolte/state/metal there: CoreAnimation's own, over Metal; not there: OpenGL ES over libsbgl, as before.
Each start of backboardd over Metal leaves a byte in state/starts, removed once it has run for 90 s: with six, state/metal goes and
the interface is OpenGL's again without anyone's help. (state/ is made by autorun, writable by every program.)"""
import sys
t = open(sys.argv[1]).read()


def r(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a)
    t = t.replace(a, b)


r('#define SBGL "/usr/local/starbite/lib/libsbgl.dylib"', '#define SBGL "/private/var/herolte/lib/libsbgl.dylib"')
r('#include <unistd.h>\n', '#include <unistd.h>\n#include <pthread.h>\n')
r('''static int
gl_wanted(void)
{
	return !scion_boot_arg_is("sbgl", "0");
}
''', '''#define HERO_METAL "/private/var/herolte/state/metal"
#define HERO_STARTS "/private/var/herolte/state/starts"

static void *
hero_lived(void *unused)
{
	(void)unused;
	sleep(90);
	unlink(HERO_STARTS);
	say("sbca: 90 s over Metal: this start counts as good\\n");
	return NULL;
}

static int
gl_wanted(void)
{
	struct stat st;
	pthread_t thread;
	if (access(HERO_METAL, F_OK) != 0) {
		return !scion_boot_arg_is("sbgl", "0");
	}
	int fd = open(HERO_STARTS, O_WRONLY | O_CREAT | O_APPEND, 0666);
	if (fd >= 0) {
		(void)write(fd, "s", 1);
		if (fstat(fd, &st) == 0 && st.st_size >= 6) {
			close(fd);
			unlink(HERO_METAL);
			unlink(HERO_STARTS);
			say("sbca: five starts over Metal did not last: OpenGL ES again\\n");
			return 1;
		}
		close(fd);
	}
	if (pthread_create(&thread, NULL, hero_lived, NULL) == 0) {
		pthread_detach(thread);
	}
	return 0;
}
''')
open(sys.argv[2], 'w').write(t)
