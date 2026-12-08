//! A tab owns its PDFium viewer. Requests contain only an operation and numeric coordinates.
use serde::Deserialize;
use std::{
    io::{self, Read, Write},
    path::Path,
    process::{Child, ChildStdin, Command, Stdio},
    sync::{mpsc, Mutex},
    thread,
    time::{Duration, Instant},
};

const MIB: usize = 1024 * 1024;
const MAX_FRAME: usize = 10 * MIB;

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "lowercase", deny_unknown_fields)]
pub enum ViewerQuery {
    Preview,
    Thumbnail,
    Layer,
    Outline,
    Text,
    Tile { column: u8, row: u8 },
}

impl ViewerQuery {
    fn request(self, index: usize) -> Result<(String, usize), String> {
        let (op, limit) = match self {
            Self::Preview => ("preview", MAX_FRAME),
            Self::Thumbnail => ("thumbnail", 128 * 1024),
            Self::Layer => ("layer", MAX_FRAME),
            Self::Outline => ("outline", 4 * MIB),
            Self::Text => ("text", 8 * MIB),
            Self::Tile { column, row } if column < 64 && row < 64 => {
                return Ok((format!("tile {index},{column},{row}\n"), 3 * MIB));
            }
            Self::Tile { .. } => return Err("Tile is outside the viewer limits.".into()),
        };
        Ok((format!("{op} {index}\n"), limit))
    }
}

pub fn worker_command() -> Result<Command, String> {
    let executable = std::env::current_exe().map_err(|_| "Cannot locate the application.")?;
    let command = Command::new(
        executable.with_file_name(format!("azeo-engine{}", std::env::consts::EXE_SUFFIX)),
    );
    #[cfg(windows)]
    let command = {
        use std::os::windows::process::CommandExt;
        let mut command = command;
        command.creation_flags(0x08000000);
        command
    };
    Ok(command)
}

fn frame(reader: &mut impl Read) -> io::Result<Vec<u8>> {
    let mut header = [0u8; 4];
    reader.read_exact(&mut header)?;
    let size = u32::from_be_bytes(header) as usize;
    if size > MAX_FRAME {
        return Err(io::Error::new(
            io::ErrorKind::InvalidData,
            "oversized frame",
        ));
    }
    let mut bytes = vec![0; size];
    reader.read_exact(&mut bytes)?;
    Ok(bytes)
}

struct Process {
    child: Option<Child>,
    input: Option<ChildStdin>,
    replies: mpsc::Receiver<Vec<u8>>,
}

impl Process {
    fn start(folder: &Path) -> Result<Self, String> {
        let mut child = worker_command()?
            .args(["1", "viewer", "source.pdf"])
            .current_dir(folder)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .map_err(|_| "Cannot start the bundled viewer.")?;
        let input = child.stdin.take().expect("piped stdin");
        let mut output = child.stdout.take().expect("piped stdout");
        let (send, replies) = mpsc::sync_channel(1);
        thread::spawn(move || {
            while let Ok(bytes) = frame(&mut output) {
                if send.send(bytes).is_err() {
                    break;
                }
            }
        });
        Ok(Self {
            child: Some(child),
            input: Some(input),
            replies,
        })
    }

    fn read(&mut self, request: &str) -> Result<Vec<u8>, String> {
        self.input
            .as_mut()
            .expect("live input")
            .write_all(request.as_bytes())
            .map_err(|_| "The PDF viewer stopped.")?;
        self.replies
            .recv_timeout(Duration::from_secs(120))
            .map_err(|_| "The PDF viewer stopped or exceeded its time limit.".into())
    }
}

impl Drop for Process {
    fn drop(&mut self) {
        drop(self.input.take()); // EOF requests orderly shutdown, including PyInstaller cleanup.
        let Some(mut child) = self.child.take() else {
            return;
        };
        thread::spawn(move || {
            let deadline = Instant::now() + Duration::from_secs(2);
            while matches!(child.try_wait(), Ok(None)) && Instant::now() < deadline {
                thread::sleep(Duration::from_millis(20));
            }
            if matches!(child.try_wait(), Ok(None)) {
                let _ = child.kill();
            }
            let _ = child.wait();
        });
    }
}

#[derive(Default)]
pub struct Viewer(Mutex<Option<Process>>);

impl Viewer {
    pub fn read(&self, folder: &Path, index: usize, query: ViewerQuery) -> Result<Vec<u8>, String> {
        let (request, limit) = query.request(index)?;
        let mut guard = self.0.try_lock().map_err(|_| "The viewer is busy.")?;
        if guard.is_none() {
            *guard = Some(Process::start(folder)?);
        }
        let result = guard.as_mut().expect("started viewer").read(&request);
        match result {
            Ok(bytes) if !bytes.is_empty() && bytes.len() <= limit => Ok(bytes),
            Ok(_) => Err("Viewer request exceeds document or output limits.".into()),
            Err(error) => {
                guard.take();
                Err(error)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn framing_rejects_excess_and_truncation() {
        assert!(frame(&mut u32::MAX.to_be_bytes().as_slice()).is_err());
        assert!(frame(&mut [0, 0, 0, 2, 1].as_slice()).is_err());
        assert_eq!(frame(&mut [0, 0, 0, 2, 1, 2].as_slice()).unwrap(), [1, 2]);
    }
}
