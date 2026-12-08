// Per-user, one-shot consumer for the local Azeo CUPS queue.
#include <cups/cups.h>
#include <errno.h>
#include <fcntl.h>
#include <pwd.h>
#include <stdbool.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <unistd.h>
#include <uuid/uuid.h>

#define MAX_BYTES (50 * 1024 * 1024)

static ipp_t *job_request(ipp_op_t operation, int id, const char *user) {
    char uri[96];
    snprintf(uri, sizeof uri, "ipp://localhost/jobs/%d", id);
    ipp_t *req = ippNewRequest(operation);
    ippAddString(req, IPP_TAG_OPERATION, IPP_TAG_URI, "job-uri", NULL, uri);
    ippAddString(req, IPP_TAG_OPERATION, IPP_TAG_NAME, "requesting-user-name", NULL, user);
    return req;
}

static const char *attribute(ipp_t *attrs, const char *key, ipp_tag_t type) {
    ipp_attribute_t *a = ippFindAttribute(attrs, key, type);
    return a ? ippGetString(a, 0, NULL) : NULL;
}

static int integer(ipp_t *attrs, const char *key, int fallback) {
    ipp_attribute_t *a = ippFindAttribute(attrs, key, IPP_TAG_INTEGER);
    return a ? ippGetInteger(a, 0) : fallback;
}

static bool same_file(int fd, const char *target) {
    int other = open(target, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    struct stat a, b;
    bool same = other >= 0 && !fstat(other, &a) && S_ISREG(a.st_mode) && !fstat(fd, &b)
                && a.st_size == b.st_size && lseek(fd, 0, SEEK_SET) == 0;
    char left[16384], right[16384];
    for (off_t n = 0; same && n < b.st_size;) {
        ssize_t count = read(fd, left, sizeof left);
        same = count > 0 && read(other, right, count) == count && !memcmp(left, right, count);
        if (same) n += count;
    }
    if (other >= 0) close(other);
    return same;
}

static bool publish_document(int id, const char *user, int number, const char *target) {
    char temp[] = ".capture-XXXXXX";
    int fd = mkstemp(temp);
    if (fd < 0) return false;
    ipp_t *req = job_request(IPP_OP_CUPS_GET_DOCUMENT, id, user);
    ippAddInteger(req, IPP_TAG_OPERATION, IPP_TAG_INTEGER, "document-number", number);
    ipp_t *reply = cupsDoIORequest(CUPS_HTTP_DEFAULT, req, "/jobs/", -1, fd);
    struct stat st;
    char header[5];
    bool ok = reply && ippGetStatusCode(reply) <= IPP_STATUS_OK_EVENTS_COMPLETE &&
              !fstat(fd, &st) && st.st_size >= 5 && st.st_size <= MAX_BYTES &&
              pread(fd, header, sizeof header, 0) == sizeof header && !memcmp(header, "%PDF-", 5) &&
              !fsync(fd);
    if (reply) ippDelete(reply);
    if (ok && link(temp, target)) ok = errno == EEXIST && same_file(fd, target);
    unlink(temp);
    close(fd);
    return ok;
}

static bool capture(const cups_job_t *job, const char *user) {
    ipp_t *attrs = cupsDoRequest(CUPS_HTTP_DEFAULT, job_request(IPP_OP_GET_JOB_ATTRIBUTES, job->id, user), "/jobs/");
    if (!attrs) return false;
    const char *owner = attribute(attrs, "job-originating-user-name", IPP_TAG_NAME);
    const char *token = attribute(attrs, "job-uuid", IPP_TAG_URI);
    const char *hold = attribute(attrs, "job-hold-until", IPP_TAG_KEYWORD);
    uuid_t uuid;
    int documents = integer(attrs, "number-of-documents", 0);
    bool ok = owner && !strcmp(owner, user) && hold && !strcmp(hold, "indefinite") &&
              token && !strncmp(token, "urn:uuid:", 9) && !uuid_parse(token + 9, uuid) &&
              documents > 0 && documents <= 32 && integer(attrs, "job-k-octets", 0) <= MAX_BYTES / 1024 &&
              integer(attrs, "copies", 1) == 1 && integer(attrs, "number-up", 1) == 1 &&
              !ippFindAttribute(attrs, "page-ranges", IPP_TAG_RANGE);
    char canonical[37], target[96];
    if (ok) uuid_unparse_lower(uuid, canonical);
    for (int n = 1; ok && n <= documents; ++n) {
        snprintf(target, sizeof target, "Print-%s-%02d.pdf", canonical, n);
        ok = publish_document(job->id, user, n, target);
    }
    ippDelete(attrs);
    if (!ok) return false;
    int dir = open(".", O_RDONLY | O_DIRECTORY);
    if (dir < 0) return false;
    ok = fsync(dir) == 0;
    close(dir);
    if (!ok) return false;
    ipp_t *reply = cupsDoRequest(CUPS_HTTP_DEFAULT, job_request(IPP_OP_RELEASE_JOB, job->id, user), "/jobs/");
    ok = reply && ippGetStatusCode(reply) <= IPP_STATUS_OK_EVENTS_COMPLETE;
    if (reply) ippDelete(reply);
    return ok;
}

int main(int argc, char **argv) {
    struct passwd *account = getpwuid(getuid());
    if (!account || argc != 3 || getuid() == 0) return 2;
    char queue[64];
    snprintf(queue, sizeof queue, "Azeo_Studio_PDF_%u", getuid());
    if (strcmp(queue, argv[1])) return 2;
    int dir = open(argv[2], O_RDONLY | O_NOFOLLOW | O_DIRECTORY);
    struct stat st;
    if (dir < 0 || fstat(dir, &st) || st.st_uid != getuid() || (st.st_mode & 077) || fchdir(dir)) return 2;
    if (flock(dir, LOCK_EX | LOCK_NB)) return errno == EWOULDBLOCK ? 0 : 2;
    struct rlimit size = {MAX_BYTES, MAX_BYTES};
    if (setrlimit(RLIMIT_FSIZE, &size)) return 2;
    signal(SIGXFSZ, SIG_IGN);
    umask(077);
    cupsSetServer("/private/var/run/cupsd");
    cupsSetUser(account->pw_name);
    cups_job_t *jobs = NULL;
    int count = cupsGetJobs2(CUPS_HTTP_DEFAULT, &jobs, queue, 1, CUPS_WHICHJOBS_ACTIVE);
    bool ok = count >= 0;
    for (int i = 0; i < count; ++i) {
        if (jobs[i].state == IPP_JSTATE_HELD && jobs[i].dest && !strcmp(jobs[i].dest, queue) &&
            jobs[i].user && !strcmp(jobs[i].user, account->pw_name) && !capture(&jobs[i], account->pw_name)) {
            fprintf(stderr, "Job %d remains held. Check PDF input, print options and inbox space.\n", jobs[i].id);
            ok = false;
        }
    }
    cupsFreeJobs(count, jobs);
    close(dir);
    return ok ? 0 : 1;
}
