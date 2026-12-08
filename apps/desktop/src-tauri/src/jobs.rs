//! FIFO admission for one-shot document operations. The desktop owns tickets and publication.
use std::{
    collections::{HashMap, VecDeque},
    sync::{
        atomic::{AtomicBool, Ordering},
        Arc, Condvar, Mutex,
    },
    time::{Duration, Instant},
};
use tauri::ipc::Channel;

const ACTIVE: usize = 2;
const WAITING: usize = 8;
pub const CANCELLED: &str = "Document operation cancelled.";

#[derive(Default)]
struct Queue {
    closing: bool,
    next: u32,
    waiting: VecDeque<u32>,
    active: usize,
    cancellable: HashMap<u32, Arc<AtomicBool>>,
}

#[derive(Clone, Default)]
pub struct Jobs(Arc<(Mutex<Queue>, Condvar)>);

pub struct Job {
    id: u32,
    jobs: Jobs,
    cancelled: Arc<AtomicBool>,
    running: bool,
}

impl Jobs {
    pub fn submit_window(
        &self,
        window: &tauri::WebviewWindow,
        notice: Option<tauri::ipc::JavaScriptChannelId>,
    ) -> Result<Job, String> {
        self.submit(notice.map(|channel| channel.channel_on(window.as_ref().clone())))
    }

    pub fn submit(&self, channel: Option<Channel<u32>>) -> Result<Job, String> {
        let (lock, wake) = &*self.0;
        let mut queue = lock.lock().map_err(|_| "Job queue unavailable.")?;
        if queue.closing {
            return Err("Workspace is closing.".into());
        }
        if queue.waiting.len() >= WAITING {
            return Err("Document job queue is full.".into());
        }
        queue.next = queue
            .next
            .checked_add(1)
            .ok_or("Job identifiers exhausted.")?;
        let id = queue.next;
        let cancelled = Arc::new(AtomicBool::new(false));
        queue.cancellable.insert(id, cancelled.clone());
        queue.waiting.push_back(id);
        let job = Job {
            id,
            jobs: self.clone(),
            cancelled,
            running: false,
        };
        drop(queue);
        wake.notify_all();
        if let Some(channel) = channel {
            channel
                .send(id)
                .map_err(|_| "Document window disconnected.")?;
        }
        Ok(job)
    }

    pub fn shutdown(&self) {
        let (lock, wake) = &*self.0;
        let mut queue = lock.lock().unwrap_or_else(|err| err.into_inner());
        queue.closing = true;
        for flag in queue.cancellable.values() {
            flag.store(true, Ordering::Release);
        }
        wake.notify_all();
        let _drained = wake.wait_timeout_while(queue, Duration::from_secs(10), |q| {
            q.active > 0 || !q.waiting.is_empty()
        });
    }

    pub fn cancel(&self, id: u32) -> Result<bool, String> {
        let (lock, wake) = &*self.0;
        let queue = lock.lock().map_err(|_| "Job queue unavailable.")?;
        if let Some(flag) = queue.cancellable.get(&id) {
            flag.store(true, Ordering::Release);
            wake.notify_all();
            Ok(true)
        } else {
            Ok(false)
        }
    }
}

impl Job {
    pub fn start(&mut self) -> Result<(), String> {
        let (lock, wake) = &*self.jobs.0;
        let deadline = Instant::now() + Duration::from_secs(120);
        let mut queue = lock.lock().map_err(|_| "Job queue unavailable.")?;
        loop {
            self.check()?;
            if queue.active < ACTIVE && queue.waiting.front() == Some(&self.id) {
                queue.waiting.pop_front();
                queue.active += 1;
                self.running = true;
                wake.notify_all();
                return Ok(());
            }
            let remaining = deadline.saturating_duration_since(Instant::now());
            if remaining.is_zero() {
                return Err("Document job exceeded its queue deadline.".into());
            }
            queue = wake
                .wait_timeout(queue, remaining)
                .map_err(|_| "Job queue unavailable.")?
                .0;
        }
    }

    pub fn check(&self) -> Result<(), String> {
        if self.cancelled.load(Ordering::Acquire) {
            Err(CANCELLED.into())
        } else {
            Ok(())
        }
    }

    // Serialize the last cancellation check with cancel(). Only the winner may publish.
    pub fn publish(&self) -> Result<(), String> {
        let mut queue = self
            .jobs
            .0
             .0
            .lock()
            .map_err(|_| "Job queue unavailable.")?;
        self.check()?;
        queue.cancellable.remove(&self.id);
        Ok(())
    }
}

impl Drop for Job {
    fn drop(&mut self) {
        let (lock, wake) = &*self.jobs.0;
        let mut queue = lock.lock().unwrap_or_else(|poison| poison.into_inner());
        queue.cancellable.remove(&self.id);
        if self.running {
            queue.active -= 1;
        } else {
            queue.waiting.retain(|id| *id != self.id);
        }
        wake.notify_all();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn shutdown_drains_active_work_and_refuses_new_tickets() {
        let jobs = Jobs::default();
        let mut job = jobs.submit(None).unwrap();
        job.start().unwrap();
        let pending = jobs.clone();
        let thread = std::thread::spawn(move || pending.shutdown());
        while job.check().is_ok() {
            std::thread::yield_now();
        }
        assert!(jobs.submit(None).is_err());
        drop(job);
        thread.join().unwrap();
    }

    #[test]
    fn bounds_cancellation_and_publication() {
        let jobs = Jobs::default();
        let mut active = Vec::new();
        for _ in 0..ACTIVE {
            let mut job = jobs.submit(None).unwrap();
            job.start().unwrap();
            active.push(job);
        }
        let mut queued = (0..WAITING)
            .map(|_| jobs.submit(None).unwrap())
            .collect::<Vec<_>>();
        assert!(jobs.submit(None).is_err());
        assert!(jobs.cancel(queued[0].id).unwrap());
        assert_eq!(queued[0].start().unwrap_err(), CANCELLED);
        queued.remove(0);
        assert!(jobs.cancel(active[0].id).unwrap());
        assert_eq!(active[0].publish().unwrap_err(), CANCELLED);
        active.remove(0);
        queued[0].start().unwrap();
        queued[0].publish().unwrap();
        assert!(!jobs.cancel(queued[0].id).unwrap());
        assert!(jobs.submit(None).is_ok());
    }
    #[test]
    fn a_waiting_job_wakes_on_cancel() {
        let jobs = Jobs::default();
        let mut first = jobs.submit(None).unwrap();
        let mut second = jobs.submit(None).unwrap();
        first.start().unwrap();
        second.start().unwrap();
        let mut waiting = jobs.submit(None).unwrap();
        let id = waiting.id;
        let thread = std::thread::spawn(move || waiting.start());
        assert!(jobs.cancel(id).unwrap());
        assert_eq!(thread.join().unwrap().unwrap_err(), CANCELLED);
    }
}
