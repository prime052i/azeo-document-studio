//! The host chooses every file grant and retains ownership of the child's private runtime.
use std::{
    ffi::OsStr,
    io,
    path::Path,
    process::{Child, ChildStdin, ChildStdout, Command, ExitStatus, Stdio},
    sync::mpsc,
    thread,
    time::{Duration, Instant},
};
use tempfile::TempDir;

const DEADLINE: Duration = Duration::from_secs(120);
const POLL: Duration = Duration::from_millis(30);

pub struct Grants<'a> {
    pub source: &'a Path,
    pub output: Option<&'a Path>,
    pub request: Option<&'a Path>,
    pub other: Option<&'a Path>,
}

impl<'a> Grants<'a> {
    pub fn read(source: &'a Path) -> Self {
        Self {
            source,
            output: None,
            request: None,
            other: None,
        }
    }
}

#[cfg(target_os = "macos")]
fn command(executable: &Path, scratch: &Path, grants: &Grants<'_>) -> io::Result<Command> {
    use std::ffi::OsString;
    let mut cmd = Command::new("/usr/bin/sandbox-exec");
    for (key, path) in [
        ("WORKER", executable),
        ("SCRATCH", scratch),
        ("SOURCE", grants.source),
        ("OUTPUT", grants.output.unwrap_or(scratch)),
        ("REQUEST", grants.request.unwrap_or(grants.source)),
        ("OTHER", grants.other.unwrap_or(grants.source)),
    ] {
        let mut param = OsString::from(key);
        param.push("=");
        param.push(path.canonicalize()?);
        cmd.arg("-D").arg(param);
    }
    cmd.arg("-p").arg(include_str!("worker.sb")).arg(executable);
    Ok(cmd)
}

#[cfg(not(target_os = "macos"))]
fn command(executable: &Path, _: &Path, _: &Grants<'_>) -> io::Result<Command> {
    Ok(Command::new(executable))
}

#[cfg(unix)]
fn configure(cmd: &mut Command) {
    use std::os::unix::process::CommandExt;
    cmd.process_group(0);
    // Only async-signal-safe libc operations may run between fork and exec.
    unsafe {
        cmd.pre_exec(|| {
            for (resource, max) in [
                (libc::RLIMIT_FSIZE, 144 * 1024 * 1024),
                (libc::RLIMIT_CPU, 120),
            ] {
                let mut limit = libc::rlimit {
                    rlim_cur: 0,
                    rlim_max: 0,
                };
                if libc::getrlimit(resource, &mut limit) != 0 {
                    return Err(io::Error::last_os_error());
                }
                limit.rlim_cur = limit.rlim_cur.min(max);
                limit.rlim_max = limit.rlim_max.min(max);
                if libc::setrlimit(resource, &limit) != 0 {
                    return Err(io::Error::last_os_error());
                }
            }
            Ok(())
        });
    }
}

#[cfg(windows)]
fn configure(cmd: &mut Command) {
    use std::os::windows::process::CommandExt;
    for key in ["SystemRoot", "WINDIR", "SystemDrive"] {
        if let Some(value) = std::env::var_os(key) {
            cmd.env(key, value);
        }
    }
    cmd.creation_flags(0x08000000);
}

pub fn private_dir(prefix: &str) -> io::Result<TempDir> {
    let mut builder = tempfile::Builder::new();
    builder.prefix(prefix);
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        builder.permissions(std::fs::Permissions::from_mode(0o700));
    }
    builder.tempdir()
}

struct OwnedChild {
    child: Child,
    reaped: bool,
}

impl OwnedChild {
    fn poll(&mut self) -> io::Result<Option<ExitStatus>> {
        #[cfg(target_os = "macos")]
        {
            // Observe exit before reaping so the group ID still belongs to this worker.
            let mut info = std::mem::MaybeUninit::<libc::siginfo_t>::zeroed();
            let result = unsafe {
                libc::waitid(
                    libc::P_PID,
                    self.child.id(),
                    info.as_mut_ptr(),
                    libc::WEXITED | libc::WNOHANG | libc::WNOWAIT,
                )
            };
            if result != 0 {
                return Err(io::Error::last_os_error());
            }
            if unsafe { info.assume_init().si_pid() } == 0 {
                return Ok(None);
            }
            self.kill_group();
        }
        let status = self.child.try_wait()?;
        self.reaped = status.is_some();
        Ok(status)
    }

    fn kill_group(&mut self) {
        #[cfg(unix)]
        unsafe {
            libc::killpg(self.child.id() as libc::pid_t, libc::SIGKILL);
        }
        #[cfg(not(unix))]
        let _ = self.child.kill();
    }
}

impl Drop for OwnedChild {
    fn drop(&mut self) {
        if !self.reaped {
            self.kill_group();
            let _ = self.child.wait();
        }
    }
}

pub struct Worker {
    pub input: Option<ChildStdin>,
    pub output: Option<ChildStdout>,
    stop: mpsc::Sender<()>,
    monitor: Option<thread::JoinHandle<()>>,
    result: mpsc::Receiver<io::Result<ExitStatus>>,
}

impl Worker {
    pub fn start<I, S>(grants: Grants<'_>, args: I, viewer: bool) -> Result<Self, String>
    where
        I: IntoIterator<Item = S>,
        S: AsRef<OsStr>,
    {
        let executable = std::env::current_exe()
            .map_err(|_| "Cannot locate the application.")?
            .with_file_name(format!("azeo-engine{}", std::env::consts::EXE_SUFFIX));
        Self::launch(&executable, grants, args, viewer)
            .map_err(|_| "Cannot start the bundled PDF worker.".into())
    }

    fn launch<I, S>(
        executable: &Path,
        grants: Grants<'_>,
        args: I,
        viewer: bool,
    ) -> io::Result<Self>
    where
        I: IntoIterator<Item = S>,
        S: AsRef<OsStr>,
    {
        let scratch = private_dir("azeo-worker-")?;
        let runtime = scratch.path().canonicalize()?;
        let mut cmd = command(executable, &runtime, &grants)?;
        cmd.env_clear()
            .env("TMPDIR", &runtime)
            .env("TMP", &runtime)
            .env("TEMP", &runtime)
            .env("LANG", "en_US.UTF-8")
            .current_dir(&runtime)
            .args(args)
            .stdin(if viewer {
                Stdio::piped()
            } else {
                Stdio::null()
            })
            .stdout(if viewer {
                Stdio::piped()
            } else {
                Stdio::null()
            })
            .stderr(Stdio::null());
        configure(&mut cmd);
        #[cfg(target_os = "macos")]
        let budget = crate::worker_limits::Budget::new(&runtime)?;
        let mut process = OwnedChild {
            child: cmd.spawn()?,
            reaped: false,
        };
        let input = process.child.stdin.take();
        let output = process.child.stdout.take();
        let (stop, stopping) = mpsc::channel();
        let (sender, result) = mpsc::sync_channel(1);
        let monitor = thread::Builder::new()
            .name("PDF worker monitor".into())
            .spawn(move || {
                #[cfg(target_os = "macos")]
                let mut sample = Instant::now();
                let outcome = loop {
                    match process.poll() {
                        Ok(Some(status)) => break Ok(status),
                        Err(error) => break Err(error),
                        Ok(None) => {}
                    }
                    #[cfg(target_os = "macos")]
                    if Instant::now() >= sample {
                        if let Err(error) = budget.check(process.child.id()) {
                            break Err(error);
                        }
                        sample = Instant::now() + Duration::from_millis(500);
                    }
                    let interval = if viewer {
                        Duration::from_millis(200)
                    } else {
                        POLL
                    };
                    if !matches!(
                        stopping.recv_timeout(interval),
                        Err(mpsc::RecvTimeoutError::Timeout)
                    ) {
                        break Err(io::Error::new(
                            io::ErrorKind::Interrupted,
                            "Worker stopped.",
                        ));
                    }
                };
                drop(process);
                drop(scratch);
                let _ = sender.send(outcome);
            })?;
        Ok(Self {
            input,
            output,
            stop,
            monitor: Some(monitor),
            result,
        })
    }

    pub fn poll(&self) -> io::Result<Option<ExitStatus>> {
        match self.result.try_recv() {
            Ok(result) => result.map(Some),
            Err(mpsc::TryRecvError::Empty) => Ok(None),
            Err(mpsc::TryRecvError::Disconnected) => {
                Err(io::Error::other("Worker monitor stopped."))
            }
        }
    }

    pub fn wait(&mut self, check: impl Fn() -> Result<(), String>) -> Result<ExitStatus, String> {
        self.wait_until(Instant::now() + DEADLINE, check)
    }

    fn wait_until(
        &mut self,
        deadline: Instant,
        check: impl Fn() -> Result<(), String>,
    ) -> Result<ExitStatus, String> {
        loop {
            check()?;
            if let Some(status) = self
                .poll()
                .map_err(|_| "The PDF worker stopped or exceeded its resource limits.")?
            {
                return Ok(status);
            }
            if Instant::now() >= deadline {
                return Err("The PDF worker exceeded its time limit.".into());
            }
            thread::sleep(POLL);
        }
    }
}

impl Drop for Worker {
    fn drop(&mut self) {
        let _ = self.stop.send(());
        if let Some(handle) = self.monitor.take() {
            let _ = handle.join();
        }
    }
}

#[cfg(all(test, target_os = "macos"))]
mod tests {
    use super::*;
    use std::{
        fs,
        io::{BufRead, Write},
        net::{TcpListener, TcpStream},
        os::unix::fs::PermissionsExt,
        path::PathBuf,
    };

    // This test doubles as a fixed child program when launched by the host test below.
    #[test]
    fn fixture_process() {
        if !std::env::var_os("TMPDIR").is_some_and(|p| {
            Path::new(&p)
                .file_name()
                .is_some_and(|name| name.to_string_lossy().starts_with("azeo-worker-"))
        }) {
            return;
        }
        let mut lines = io::stdin().lock().lines();
        let Some(Ok(mode)) = lines.next() else {
            thread::sleep(Duration::from_secs(60));
            return;
        };
        let source = PathBuf::from(lines.next().unwrap().unwrap());
        let out = PathBuf::from(lines.next().unwrap().unwrap());
        if mode == "permissions" {
            assert_eq!(fs::read(&source).unwrap(), b"selected");
            assert!(fs::read(source.with_file_name("unselected")).is_err());
            assert!(fs::write(&source, b"forbidden").is_err());
            assert!(fs::write(source.with_file_name("new"), b"forbidden").is_err());
            assert!(TcpListener::bind(("127.0.0.1", 0)).is_err());
            let endpoint = lines.next().unwrap().unwrap();
            assert!(TcpStream::connect(endpoint).is_err());
            assert!(std::env::var_os("PATH").is_none());
            fs::write("scratch-file", b"private").unwrap();
            assert_eq!(
                fs::metadata(".").unwrap().permissions().mode() & 0o777,
                0o700
            );
            for (resource, max) in [
                (libc::RLIMIT_CPU, 120),
                (libc::RLIMIT_FSIZE, 144 * 1024 * 1024),
            ] {
                let mut limit = libc::rlimit {
                    rlim_cur: 0,
                    rlim_max: 0,
                };
                assert_eq!(unsafe { libc::getrlimit(resource, &mut limit) }, 0);
                assert!(limit.rlim_cur <= max && limit.rlim_max <= max);
            }
            fs::write(out, b"verified").unwrap();
        } else if mode == "disk" {
            for i in 0..4 {
                fs::File::create(format!("sparse-{i}"))
                    .unwrap()
                    .set_len(128 * 1024 * 1024)
                    .unwrap();
            }
            fs::write(out, b"over budget").unwrap();
            thread::sleep(Duration::from_secs(60));
        } else if mode == "crash" {
            std::process::exit(17);
        } else {
            let leaf = Command::new(std::env::current_exe().unwrap())
                .args(["--exact", "worker::tests::fixture_process", "--nocapture"])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .spawn()
                .unwrap();
            fs::write(
                out,
                format!(
                    "{} {} {}",
                    std::process::id(),
                    leaf.id(),
                    std::env::current_dir().unwrap().display()
                ),
            )
            .unwrap();
            thread::sleep(Duration::from_secs(60));
            // The supervising host normally terminates this whole group.
            let mut leaf = leaf;
            leaf.kill().unwrap();
            leaf.wait().unwrap();
        }
    }

    #[test]
    fn permissions_crash_timeout_and_subsequent_success() {
        let folder = private_dir("azeo-grants-").unwrap();
        let src = folder.path().join("source with spaces");
        let out = folder.path().join("output");
        fs::write(&src, b"selected").unwrap();
        fs::write(src.with_file_name("unselected"), b"private").unwrap();
        let listener = TcpListener::bind(("127.0.0.1", 0)).unwrap();
        let endpoint = listener.local_addr().unwrap();
        let launch = |mode: &str| {
            fs::write(&out, b"").unwrap();
            let mut grants = Grants::read(&src);
            grants.output = Some(&out);
            let mut worker = Worker::launch(
                &std::env::current_exe().unwrap(),
                grants,
                ["--exact", "worker::tests::fixture_process", "--nocapture"],
                true,
            )
            .unwrap();
            writeln!(
                worker.input.take().unwrap(),
                "{mode}\n{}\n{}\n{endpoint}",
                src.display(),
                out.display()
            )
            .unwrap();
            worker
        };
        let mut crash = launch("crash");
        assert_eq!(crash.wait(|| Ok(())).unwrap().code(), Some(17));
        drop(crash);
        let mut hung = launch("timeout");
        let limit = Instant::now() + Duration::from_secs(8);
        let ready = loop {
            let text = fs::read_to_string(&out).unwrap();
            if text.splitn(3, ' ').count() == 3 {
                break text;
            }
            assert!(Instant::now() < limit, "worker fixture failed to start");
            thread::sleep(POLL);
        };
        let mut fields = ready.splitn(3, ' ');
        let group: u32 = fields.next().unwrap().parse().unwrap();
        let leaf: i32 = fields.next().unwrap().parse().unwrap();
        let runtime = PathBuf::from(fields.next().unwrap());
        assert!(crate::worker_limits::memory(group).unwrap() > 0);
        assert!(hung
            .wait_until(Instant::now(), || Ok(()))
            .unwrap_err()
            .contains("time limit"));
        drop(hung);
        assert!(!runtime.exists());
        let deadline = Instant::now() + Duration::from_secs(3);
        while unsafe { libc::kill(leaf, 0) } == 0 {
            assert!(
                Instant::now() < deadline,
                "worker descendant survived timeout"
            );
            thread::sleep(POLL);
        }
        let mut disk = launch("disk");
        assert!(disk
            .wait_until(Instant::now() + Duration::from_secs(8), || Ok(()))
            .unwrap_err()
            .contains("resource limits"));
        assert_eq!(fs::read(&out).unwrap(), b"over budget");
        assert!(launch("permissions").wait(|| Ok(())).unwrap().success());
        assert_eq!(fs::read(out).unwrap(), b"verified");
        assert_eq!(fs::read(src).unwrap(), b"selected");
    }
}
