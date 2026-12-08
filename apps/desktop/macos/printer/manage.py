"""Install or remove the current account's local Studio PDF queue and launch agent."""
import argparse
import pwd
import os
from pathlib import Path
import plistlib
import subprocess
import sys

QUEUE = f"Azeo_Studio_PDF_{os.getuid()}"
LABEL = "studio.azeo.documents.print-capture"
DOMAIN = f"gui/{os.getuid()}"
SOCKET = "/private/var/run/cupsd"
MARKER = f"Azeo local print inbox for uid {os.getuid()}"
AGENT = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
INBOX = Path.home() / "Library/Application Support/Azeo Document Studio/Print Inbox"


def command(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(args, text=True, capture_output=True, check=check, stdin=subprocess.DEVNULL,
                          env={**os.environ, "LC_ALL": "C", "CUPS_SERVER": SOCKET})


def queue_exists() -> bool:
    # A successful scheduler probe distinguishes an absent queue from an offline scheduler.
    if "scheduler is running" not in command("/usr/bin/lpstat", "-r").stdout:
        raise ValueError("The local CUPS scheduler is unavailable")
    result = command("/usr/bin/lpstat", "-l", "-p", QUEUE, check=False)
    if result.returncode and any(msg in result.stderr + result.stdout for msg in ("Unknown destination", "Invalid destination name")):
        return False
    result.check_returncode()
    if MARKER not in result.stdout:
        raise ValueError("A different queue already uses this name")
    return True


def configuration(app: Path) -> dict:
    helper = app / "Contents/MacOS/azeo-print-capture"
    return {"Label": LABEL, "ProgramArguments": [str(helper), QUEUE, str(INBOX)],
            "RunAtLoad": True, "StartInterval": 10, "ProcessType": "Background"}


def validate_agent(expected: dict) -> bool:
    if not AGENT.exists():
        return False
    if AGENT.is_symlink() or plistlib.loads(AGENT.read_bytes()) != expected:
        raise ValueError("The existing launch agent differs from the Studio configuration")
    return True


def install(app: Path) -> None:
    expected = configuration(app)
    helper = Path(expected["ProgramArguments"][0])
    ppd = Path(__file__).resolve().with_name("queue.ppd")
    if not helper.is_file() or not ppd.is_file():
        raise ValueError("The installed Mac bundle and its printer resources are required")
    command("/usr/bin/codesign", "--verify", "--deep", "--strict", str(app))
    known_queue = queue_exists()
    known_agent = validate_agent(expected)
    INBOX.mkdir(mode=0o700, parents=True, exist_ok=True)
    st = INBOX.lstat()
    if INBOX.is_symlink() or not INBOX.is_dir() or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError("Print Inbox must be a private directory owned by this account")
    state = INBOX / ".capture-state"
    state.mkdir(mode=0o700, exist_ok=True)
    if state.is_symlink() or not state.is_dir() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError("Invalid print receipt directory")
    epoch = state / "started"
    if not epoch.exists():
        with epoch.open("xb"):
            pass
    AGENT.parent.mkdir(mode=0o700, exist_ok=True)
    created_queue = created_agent = False
    try:
        if not known_queue:
            command("/usr/sbin/lpadmin", "-p", QUEUE, "-v", "file:/dev/null", "-P", str(ppd),
                    "-D", "Azeo Studio PDF", "-L", MARKER, "-u", "allow:" + pwd.getpwuid(os.getuid()).pw_name,
                    "-o", "printer-is-shared=false", "-o", "job-hold-until-default=indefinite",
                    "-o", "job-cancel-after-default=0", "-E")
            created_queue = True
        if not known_agent:
            with AGENT.open("xb") as out:
                created_agent = True
                plistlib.dump(expected, out)
        if command("/bin/launchctl", "print", DOMAIN + "/" + LABEL, check=False).returncode:
            command("/bin/launchctl", "bootstrap", DOMAIN, str(AGENT))
    except (OSError, subprocess.CalledProcessError):
        if created_agent:
            AGENT.unlink(missing_ok=True)
        if created_queue and not command("/usr/bin/lpstat", "-o", QUEUE).stdout.strip():
            command("/usr/sbin/lpadmin", "-x", QUEUE)
        raise


def remove(app: Path) -> None:
    known_queue = queue_exists()
    known_agent = validate_agent(configuration(app))
    if known_queue:
        # Stop new submissions while checking for outstanding work.
        command("/usr/sbin/lpadmin", "-p", QUEUE, "-o", "printer-is-accepting-jobs=false")
        try:
            # A macOS application may have already completed a no-hold job.
            # Give its retained document a final capture before retiring the queue.
            command(str(app / "Contents/MacOS/azeo-print-capture"), QUEUE, str(INBOX))
            if command("/usr/bin/lpstat", "-o", QUEUE).stdout.strip():
                raise ValueError("Pending print jobs must finish or be cancelled by their owner")
            command("/usr/sbin/lpadmin", "-x", QUEUE)
        except (ValueError, subprocess.CalledProcessError):
            command("/usr/sbin/lpadmin", "-p", QUEUE, "-o", "printer-is-accepting-jobs=true")
            raise
    if known_agent:
        if not command("/bin/launchctl", "print", DOMAIN + "/" + LABEL, check=False).returncode:
            command("/bin/launchctl", "bootout", DOMAIN + "/" + LABEL)
        AGENT.unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "remove"))
    parser.add_argument("--app", type=Path, default=Path("/Applications/Azeo Document Studio.app"))
    args = parser.parse_args()
    if sys.platform != "darwin" or os.getuid() == 0:
        parser.error("Run as the Mac account that will receive printed PDFs")
    try:
        (install if args.action == "install" else remove)(args.app.resolve(strict=True))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(getattr(exc, "stderr", None) or str(exc), file=sys.stderr)
        return 1
    print(f"{QUEUE} {args.action} complete. Print inbox: {INBOX}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
