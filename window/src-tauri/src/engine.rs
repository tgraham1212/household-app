//! Starting the engine, waiting for it, and making sure it never outlives this program.
//!
//! This is the only file that touches the network, and only this PC's own
//! address: once to ask Windows for a free port, and then to see whether the
//! engine is answering on it.

use std::collections::VecDeque;
use std::io::{BufRead, BufReader};
use std::net::{Ipv4Addr, SocketAddr, TcpListener, TcpStream};
use std::os::windows::process::CommandExt;
use std::process::{Child, ChildStderr, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

use crate::address::THIS_PC;
use crate::app_folder::AppFolder;
use crate::message::{self, Problem};

/// How long the engine is given to answer (requirement 5.18).
const START_LIMIT: Duration = Duration::from_secs(15);
/// How many lines of the engine's error output are kept for a message.
const KEPT_LINES: usize = 20;
/// The setting through which the engine is handed its start-up key.
const START_KEY_SETTING: &str = "HOUSEHOLD_START_KEY";
/// Windows: start the program with no console window.
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

type LastWords = Arc<Mutex<VecDeque<String>>>;

/// Put this program in a Windows "job" that ends every member when the job
/// closes. Everything this program starts joins the job, so when this program
/// ends, however it ends, Windows ends the engine and the browser part too
/// (requirement 5.13). The returned job must be kept for the program's life.
pub fn end_everything_with_this_program() -> Result<win32job::Job, String> {
    let set_up = || -> Result<win32job::Job, win32job::JobError> {
        let job = win32job::Job::create()?;
        let mut limits = job.query_extended_limit_info()?;
        limits.limit_kill_on_job_close();
        job.set_extended_limit_info(&limits)?;
        job.assign_current_process()?;
        Ok(job)
    };
    set_up()
        .map_err(|error| format!("Windows would not set up the job that stops the engine: {error}"))
}

/// A port on this PC that nothing is using, chosen by Windows.
pub fn free_port() -> std::io::Result<u16> {
    Ok(TcpListener::bind((Ipv4Addr::LOCALHOST, 0))?
        .local_addr()?
        .port())
}

/// A start-up key: 32 random bytes from Windows, written as 64 hex digits.
pub fn new_key() -> Result<String, String> {
    let mut bytes = [0u8; 32];
    getrandom::fill(&mut bytes)
        .map_err(|error| format!("Windows gave no random numbers for the key: {error}"))?;
    Ok(bytes.iter().map(|byte| format!("{byte:02x}")).collect())
}

/// The address that exchanges the start-up key for a session (requirement 5.9).
pub fn entrance(port: u16, key: &str) -> String {
    format!("http://{THIS_PC}:{port}/enter?key={key}")
}

fn answering(port: u16) -> bool {
    let address = SocketAddr::from((Ipv4Addr::LOCALHOST, port));
    TcpStream::connect_timeout(&address, Duration::from_millis(200)).is_ok()
}

fn keep_last_words(output: ChildStderr, kept: LastWords) {
    std::thread::spawn(move || {
        for line in BufReader::new(output).split(b'\n').map_while(Result::ok) {
            let line = String::from_utf8_lossy(&line).trim_end().to_string();
            let mut kept = kept.lock().unwrap_or_else(|poisoned| poisoned.into_inner());
            if kept.len() == KEPT_LINES {
                kept.pop_front();
            }
            kept.push_back(line);
        }
    });
}

fn words(kept: &LastWords) -> Vec<String> {
    // A moment for the reader to collect what the engine wrote as it went.
    std::thread::sleep(Duration::from_millis(200));
    kept.lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner())
        .iter()
        .cloned()
        .collect()
}

/// An engine that is running and answering.
pub struct Engine {
    pub port: u16,
    key: String,
    process: Child,
    last_words: LastWords,
}

/// Start the engine on a free port with a new start-up key, and wait until it answers.
pub fn start(folder: &AppFolder) -> Result<Engine, Problem> {
    let port = free_port()
        .map_err(|error| Problem::Other(format!("Windows gave no free port: {error}")))?;
    let key = new_key().map_err(Problem::Other)?;

    let mut process = Command::new(&folder.python)
        // -I: nothing in the folder this program was started from, and no stray
        // PYTHON setting, can change what Python runs.
        .args([
            "-I",
            "-m",
            "household.launcher",
            "--no-browser",
            "--port",
            &port.to_string(),
        ])
        .current_dir(&folder.root)
        // In the environment, not on the command line, which other programs can read.
        .env(START_KEY_SETTING, &key)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .creation_flags(CREATE_NO_WINDOW)
        .spawn()
        .map_err(|error| Problem::Other(format!("The engine's Python would not start: {error}")))?;

    let last_words: LastWords = Arc::new(Mutex::new(VecDeque::new()));
    if let Some(output) = process.stderr.take() {
        keep_last_words(output, last_words.clone());
    }

    let deadline = Instant::now() + START_LIMIT;
    loop {
        if answering(port) {
            return Ok(Engine {
                port,
                key,
                process,
                last_words,
            });
        }
        let ended = !matches!(process.try_wait(), Ok(None));
        if ended || Instant::now() >= deadline {
            let _ = process.kill();
            return Err(Problem::EngineDidNotStart {
                waited_seconds: if ended {
                    None
                } else {
                    Some(START_LIMIT.as_secs())
                },
                last_words: words(&last_words),
            });
        }
        std::thread::sleep(Duration::from_millis(50));
    }
}

impl Engine {
    pub fn entrance(&self) -> String {
        entrance(self.port, &self.key)
    }

    /// From now on, if the engine ends while this program is running, say so
    /// and end this program too (requirement 5.18).
    pub fn watch(mut self) {
        std::thread::spawn(move || {
            let _ = self.process.wait();
            message::show(
                &Problem::EngineStopped {
                    last_words: words(&self.last_words),
                }
                .text(),
            );
            std::process::exit(1);
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_key_is_32_random_bytes_as_64_hex_digits() {
        let key = new_key().unwrap();
        assert_eq!(key.len(), 64);
        assert!(key
            .chars()
            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase()));
    }

    #[test]
    fn two_keys_differ() {
        assert_ne!(new_key().unwrap(), new_key().unwrap());
    }

    #[test]
    fn a_free_port_is_on_this_pc_and_unused() {
        let port = free_port().unwrap();
        assert!(port >= 1024);
        assert!(
            !answering(port),
            "nothing is listening on a port that was just released"
        );
        let listener = TcpListener::bind((Ipv4Addr::LOCALHOST, port)).unwrap();
        assert_eq!(listener.local_addr().unwrap().ip(), Ipv4Addr::LOCALHOST);
        assert!(answering(port));
    }

    #[test]
    fn the_entrance_is_on_this_pc_and_passes_the_address_rule() {
        let address = entrance(50123, "abc");
        assert_eq!(address, "http://127.0.0.1:50123/enter?key=abc");
        assert!(crate::address::is_engine_address(
            &tauri::Url::parse(&address).unwrap(),
            50123
        ));
    }
}
