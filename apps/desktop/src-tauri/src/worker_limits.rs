//! Sample a macOS worker group, including the freezer's loader, and its private scratch directory.
use cap_std::fs::Dir;
use std::{
    io,
    mem::{size_of, size_of_val, MaybeUninit},
    path::{Path, PathBuf},
};

const RSS: u64 = 768 * 1024 * 1024;
const SCRATCH: u64 = 384 * 1024 * 1024;
const ENTRIES: usize = 4096;

pub fn memory(group: u32) -> io::Result<u64> {
    let mut pids = [0i32; 9];
    // proc_listpids returns the byte count, truncated at the supplied buffer size.
    let bytes = unsafe {
        libc::proc_listpids(
            2, /* PROC_PGRP_ONLY */
            group,
            pids.as_mut_ptr().cast(),
            size_of_val(&pids) as i32,
        )
    };
    if bytes < 0 {
        return Err(io::Error::last_os_error());
    }
    if bytes as usize >= size_of_val(&pids) {
        return Err(io::Error::other("PDF worker process limit exceeded."));
    }
    let mut rss = 0u64;
    for &pid in &pids[..bytes as usize / size_of::<i32>()] {
        let mut task = MaybeUninit::<libc::proc_taskinfo>::uninit();
        let size = size_of::<libc::proc_taskinfo>() as i32;
        let read = unsafe {
            libc::proc_pidinfo(
                pid,
                libc::PROC_PIDTASKINFO,
                0,
                task.as_mut_ptr().cast(),
                size,
            )
        };
        if read == size {
            // libproc initialized the full structure.
            rss = rss.saturating_add(unsafe { task.assume_init() }.pti_resident_size);
        } else {
            let error = io::Error::last_os_error();
            if error.raw_os_error() != Some(libc::ESRCH) {
                return Err(error);
            }
        }
    }
    Ok(rss)
}

fn scratch_budget(root: &Dir, max_bytes: u64, max_entries: usize) -> io::Result<()> {
    let mut folders = vec![PathBuf::new()];
    let mut entries = 0;
    let mut bytes = 0u64;
    while let Some(folder) = folders.pop() {
        let dir = if folder.as_os_str().is_empty() {
            root.entries()
        } else {
            root.read_dir(&folder)
        };
        let items = match dir {
            Err(e) if e.kind() == io::ErrorKind::NotFound => continue,
            other => other?,
        };
        for item in items {
            let name = folder.join(item?.file_name());
            entries += 1;
            if entries > max_entries {
                return Err(io::Error::other("PDF worker scratch entry limit exceeded."));
            }
            let info = match root.symlink_metadata(&name) {
                Err(e) if e.kind() == io::ErrorKind::NotFound => continue,
                other => other?,
            };
            if info.is_dir() {
                folders.push(name);
            } else if info.is_file() {
                bytes = bytes.saturating_add(info.len());
                if bytes > max_bytes {
                    return Err(io::Error::other("PDF worker scratch byte limit exceeded."));
                }
            }
        }
    }
    Ok(())
}

pub struct Budget(Dir);

impl Budget {
    pub fn new(root: &Path) -> io::Result<Self> {
        Ok(Self(Dir::open_ambient_dir(
            root,
            cap_std::ambient_authority(),
        )?))
    }

    pub fn check(&self, pid: u32) -> io::Result<()> {
        if memory(pid)? > RSS {
            return Err(io::Error::other("PDF worker memory limit exceeded."));
        }
        scratch_budget(&self.0, SCRATCH, ENTRIES)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;
    #[test]
    fn scratch_accounts_nested_files_without_following_links() {
        let root = tempfile::tempdir().unwrap();
        let nested = root.path().join("nested");
        fs::create_dir(&nested).unwrap();
        fs::write(nested.join("payload"), [0; 16]).unwrap();
        std::os::unix::fs::symlink("/", root.path().join("link")).unwrap();
        let dir = Budget::new(root.path()).unwrap();
        assert!(scratch_budget(&dir.0, 16, 3).is_ok());
        assert!(scratch_budget(&dir.0, 15, 3).is_err());
        assert!(scratch_budget(&dir.0, 16, 2).is_err());
    }
}
