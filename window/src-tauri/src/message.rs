//! What the window program says when it cannot do its job (requirement 5.18).
//!
//! Each problem has a plain message that names what is wrong and what to do.

use std::path::PathBuf;

use windows_sys::Win32::UI::WindowsAndMessaging::{
    MessageBoxW, MB_ICONERROR, MB_OK, MB_SETFOREGROUND, MB_TOPMOST,
};

pub enum Problem {
    /// No project folder was found above this program.
    NoAppFolder { looked_from: PathBuf },
    /// The project's virtual environment, or its Python, is missing.
    NoEnginePython { expected: PathBuf },
    /// The screen has not been built.
    NoBuiltScreen { expected: PathBuf },
    /// The engine was started and did not answer in time, or ended first.
    EngineDidNotStart {
        waited_seconds: Option<u64>,
        last_words: Vec<String>,
    },
    /// The engine ended while the window was open.
    EngineStopped { last_words: Vec<String> },
    /// Anything else, with the detail the system gave.
    Other(String),
}

fn quoted(last_words: &[String]) -> String {
    if last_words.is_empty() {
        "The engine said nothing before it stopped.".to_string()
    } else {
        format!("The engine's last words:\n{}", last_words.join("\n"))
    }
}

impl Problem {
    pub fn text(&self) -> String {
        match self {
            Problem::NoAppFolder { looked_from } => format!(
                "Household could not find its app folder.\n\n\
                 This program has to sit inside the Household project folder. \
                 It looked in this folder and every folder above it:\n{}\n\n\
                 To fix it, open a terminal in the project folder and run:\n\
                 npm --prefix window run build\n\
                 npm --prefix window run shortcut",
                looked_from.display()
            ),
            Problem::NoEnginePython { expected } => format!(
                "Household could not find the engine's Python.\n\n\
                 It should be here:\n{}\n\n\
                 To fix it, open a terminal in the project folder and run:\n\
                 uv sync",
                expected.display()
            ),
            Problem::NoBuiltScreen { expected } => format!(
                "Household could not find its screen.\n\n\
                 The built screen should be here:\n{}\n\n\
                 To fix it, open a terminal in the project folder and run:\n\
                 npm --prefix ui run build",
                expected.display()
            ),
            Problem::EngineDidNotStart {
                waited_seconds,
                last_words,
            } => {
                let what = match waited_seconds {
                    Some(seconds) => format!("It had not answered after {seconds} seconds."),
                    None => "It stopped before it answered.".to_string(),
                };
                format!(
                    "The Household engine did not start.\n\n{what}\n\n{}",
                    quoted(last_words)
                )
            }
            Problem::EngineStopped { last_words } => format!(
                "The Household engine has stopped, so this window has nothing more to show.\n\n\
                 Close this message and start Household again.\n\n{}",
                quoted(last_words)
            ),
            Problem::Other(detail) => format!("Household could not start.\n\n{detail}"),
        }
    }
}

/// Show a message in a standard Windows message box and wait for it to be closed.
#[allow(unsafe_code)]
pub fn show(text: &str) {
    let wide = |words: &str| {
        words
            .encode_utf16()
            .chain(std::iter::once(0))
            .collect::<Vec<u16>>()
    };
    let (text, title) = (wide(text), wide("Household"));
    // SAFETY: both pointers are to NUL-terminated UTF-16 text that lives until
    // the call returns, and a null owner window is allowed.
    unsafe {
        MessageBoxW(
            std::ptr::null_mut(),
            text.as_ptr(),
            title.as_ptr(),
            MB_OK | MB_ICONERROR | MB_SETFOREGROUND | MB_TOPMOST,
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_missing_app_folder_says_where_it_looked_and_how_to_rebuild() {
        let text = Problem::NoAppFolder {
            looked_from: PathBuf::from(r"C:\somewhere\else"),
        }
        .text();
        assert!(text.contains("could not find its app folder"));
        assert!(text.contains(r"C:\somewhere\else"));
        assert!(text.contains("npm --prefix window run build"));
        assert!(text.contains("npm --prefix window run shortcut"));
    }

    #[test]
    fn a_missing_python_says_to_run_uv_sync() {
        let text = Problem::NoEnginePython {
            expected: PathBuf::from(r"C:\app\.venv\Scripts\python.exe"),
        }
        .text();
        assert!(text.contains("could not find the engine's Python"));
        assert!(text.contains(r"C:\app\.venv\Scripts\python.exe"));
        assert!(text.contains("uv sync"));
    }

    #[test]
    fn a_missing_screen_says_to_build_it() {
        let text = Problem::NoBuiltScreen {
            expected: PathBuf::from(r"C:\app\ui\dist\index.html"),
        }
        .text();
        assert!(text.contains("could not find its screen"));
        assert!(text.contains(r"C:\app\ui\dist\index.html"));
        assert!(text.contains("npm --prefix ui run build"));
    }

    #[test]
    fn an_engine_that_did_not_start_is_quoted() {
        let last_words = vec![
            "Traceback".to_string(),
            "ModuleNotFoundError: fastapi".to_string(),
        ];
        let slow = Problem::EngineDidNotStart {
            waited_seconds: Some(15),
            last_words: last_words.clone(),
        }
        .text();
        assert!(slow.contains("engine did not start"));
        assert!(slow.contains("had not answered after 15 seconds"));
        assert!(slow.contains("Traceback\nModuleNotFoundError: fastapi"));

        let ended = Problem::EngineDidNotStart {
            waited_seconds: None,
            last_words,
        }
        .text();
        assert!(ended.contains("engine did not start"));
        assert!(ended.contains("stopped before it answered"));

        let silent = Problem::EngineDidNotStart {
            waited_seconds: Some(15),
            last_words: vec![],
        }
        .text();
        assert!(silent.contains("said nothing"));
    }

    #[test]
    fn an_engine_that_stopped_says_to_start_again() {
        let text = Problem::EngineStopped {
            last_words: vec!["killed".to_string()],
        }
        .text();
        assert!(text.contains("engine has stopped"));
        assert!(text.contains("start Household again"));
        assert!(text.contains("killed"));
    }

    #[test]
    fn anything_else_carries_its_detail() {
        assert!(Problem::Other("no free port".to_string())
            .text()
            .contains("no free port"));
    }
}
