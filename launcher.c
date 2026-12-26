#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>

#ifndef HL2_SHARE_DIR
#error "HL2_SHARE_DIR is not defined"
#endif
#ifndef HL2_LIBEXEC_DIR
#error "HL2_LIBEXEC_DIR is not defined"
#endif

#ifndef HL2_SYSTEM_LIBDIR
#if defined(__LP64__)
#define HL2_SYSTEM_LIBDIR "/usr/lib64"
#else
#define HL2_SYSTEM_LIBDIR "/usr/lib"
#endif
#endif

static int mkdir_p(const char *path)
{
	char buf[PATH_MAX];
	char *p;
	struct stat st;

	if (strlen(path) >= sizeof(buf)) {
		fprintf(stderr, "hl2: path too long: %s\n", path);
		return -1;
	}
	strcpy(buf, path);
	for (p = buf + 1; *p; p++) {
		if (*p != '/')
			continue;
		*p = 0;
		if (mkdir(buf, 0755) != 0 && errno != EEXIST) {
			fprintf(stderr, "hl2: mkdir %s: %s\n", buf, strerror(errno));
			return -1;
		}
		*p = '/';
	}
	if (mkdir(buf, 0755) != 0 && errno != EEXIST) {
		fprintf(stderr, "hl2: mkdir %s: %s\n", buf, strerror(errno));
		return -1;
	}
	if (stat(buf, &st) != 0 || !S_ISDIR(st.st_mode)) {
		fprintf(stderr, "hl2: %s is not a directory\n", buf);
		return -1;
	}
	return 0;
}

static int symlink_if_missing(const char *target, const char *linkpath, int only_if_symlink)
{
	struct stat st;

	if (lstat(linkpath, &st) == 0) {
		if (S_ISLNK(st.st_mode))
			unlink(linkpath);
		else if (only_if_symlink) {
			fprintf(stderr, "hl2: %s exists and is not a symlink\n", linkpath);
			return -1;
		} else
			return 0;
	}
	if (symlink(target, linkpath) != 0 && errno != EEXIST) {
		fprintf(stderr, "hl2: symlink %s -> %s: %s\n", linkpath, target, strerror(errno));
		return -1;
	}
	return 0;
}

int main(int argc, char **argv)
{
	const char *home = getenv("HOME");
	const char *xdg_data = getenv("XDG_DATA_HOME");
	const char *xdg_cache = getenv("XDG_CACHE_HOME");
	const char *xdg_config = getenv("XDG_CONFIG_HOME");
	const char *runtime = getenv("XDG_RUNTIME_DIR");
	char data[PATH_MAX], cache[PATH_MAX], config[PATH_MAX];
	char tmp[PATH_MAX], shim[PATH_MAX], pathbuf[PATH_MAX];
	char runtimebuf[64];
	const char *ld;
	char *newargv[6 + 9 + 1];
	int i;

	if (!home) {
		fprintf(stderr, "hl2: HOME is not set\n");
		return 1;
	}

	snprintf(data, sizeof(data), "%s/ru.sashikknox/hl2",
	    xdg_data && *xdg_data ? xdg_data : (snprintf(pathbuf, sizeof(pathbuf), "%s/.local/share", home), pathbuf));
	snprintf(cache, sizeof(cache), "%s/ru.sashikknox/hl2",
	    xdg_cache && *xdg_cache ? xdg_cache : (snprintf(pathbuf, sizeof(pathbuf), "%s/.cache", home), pathbuf));
	snprintf(config, sizeof(config), "%s/ru.sashikknox/hl2",
	    xdg_config && *xdg_config ? xdg_config : (snprintf(pathbuf, sizeof(pathbuf), "%s/.config", home), pathbuf));

	snprintf(tmp, sizeof(tmp), "%s/tmp", cache);
	snprintf(shim, sizeof(shim), "%s/shim", cache);

	setenv("HOME", data, 1);
	setenv("XDG_DATA_HOME", data, 1);
	setenv("XDG_CACHE_HOME", cache, 1);
	setenv("XDG_CONFIG_HOME", config, 1);
	setenv("TMPDIR", tmp, 1);
	if (!runtime || !*runtime) {
		snprintf(runtimebuf, sizeof(runtimebuf), "/run/user/%ld", (long)getuid());
		setenv("XDG_RUNTIME_DIR", runtimebuf, 1);
	}
	setenv("PULSE_PROP_media.role", "x-maemo", 1);
	setenv("SDL_VIDEODRIVER", "wayland", 0);

	if (mkdir_p(shim) != 0 || mkdir_p(tmp) != 0 || mkdir_p(config) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/home", data);
	if (mkdir_p(pathbuf) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/hl2/bin", data);
	if (mkdir_p(pathbuf) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/hl2/save", data);
	if (mkdir_p(pathbuf) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/hl2/cfg", data);
	if (mkdir_p(pathbuf) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/hl2/download", data);
	if (mkdir_p(pathbuf) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/platform", data);
	if (mkdir_p(pathbuf) != 0)
		return 1;

	snprintf(pathbuf, sizeof(pathbuf), "%s/libGLESv3.so", shim);
	if (symlink_if_missing(HL2_SYSTEM_LIBDIR "/libGLESv2.so.2", pathbuf, 0) != 0)
		return 1;

	snprintf(pathbuf, sizeof(pathbuf), "%s/bin", data);
	if (symlink_if_missing(HL2_SHARE_DIR "/lib", pathbuf, 1) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/hl2/bin/client.so", data);
	if (symlink_if_missing(HL2_SHARE_DIR "/lib/libclient.so", pathbuf, 0) != 0)
		return 1;
	snprintf(pathbuf, sizeof(pathbuf), "%s/hl2/bin/server.so", data);
	if (symlink_if_missing(HL2_SHARE_DIR "/lib/libserver.so", pathbuf, 0) != 0)
		return 1;

	ld = getenv("LD_LIBRARY_PATH");
	if (ld && *ld)
		snprintf(pathbuf, sizeof(pathbuf), "%s:%s:%s", shim, HL2_SHARE_DIR "/lib", ld);
	else
		snprintf(pathbuf, sizeof(pathbuf), "%s:%s", shim, HL2_SHARE_DIR "/lib");
	setenv("LD_LIBRARY_PATH", pathbuf, 1);

	if (chdir(data) != 0) {
		fprintf(stderr, "hl2: chdir %s: %s\n", data, strerror(errno));
		return 1;
	}

	newargv[0] = "hl2_launcher";
	newargv[1] = "-game";
	newargv[2] = "hl2";
	newargv[3] = "-novid";
	newargv[4] = "+touch_enable";
	newargv[5] = "1";
	for (i = 1; i < argc && i < 10; i++)
		newargv[5 + i] = argv[i];
	newargv[5 + i] = NULL;

	execv(HL2_LIBEXEC_DIR "/hl2_launcher", newargv);
	fprintf(stderr, "hl2: exec %s/hl2_launcher: %s\n", HL2_LIBEXEC_DIR, strerror(errno));
	return 1;
}
