//! Finding the app: the project folder this program sits inside.
//!
//! The rule is the engine's own (`config.project_root`): the nearest folder
//! above this program that holds `pyproject.toml` and an `openspec` folder.

use std::path::{Path, PathBuf};

use crate::message::Problem;

pub struct AppFolder {
    pub root: PathBuf,
    /// The engine's Python, inside the project's virtual environment.
    pub python: PathBuf,
}

/// The nearest folder at or above `from` that is the app's project folder.
pub fn find(from: &Path) -> Option<PathBuf> {
    from.ancestors()
        .find(|folder| folder.join("pyproject.toml").is_file() && folder.join("openspec").is_dir())
        .map(Path::to_path_buf)
}

/// Check that the two things the window needs are there: the engine's Python
/// and the built screen. Each missing one has its own message.
pub fn check(root: PathBuf) -> Result<AppFolder, Problem> {
    let python = root.join(".venv").join("Scripts").join("python.exe");
    if !python.is_file() {
        return Err(Problem::NoEnginePython { expected: python });
    }
    let screen = root.join("ui").join("dist").join("index.html");
    if !screen.is_file() {
        return Err(Problem::NoBuiltScreen { expected: screen });
    }
    Ok(AppFolder { root, python })
}

/// Find and check the app folder, starting from where this program is.
pub fn locate() -> Result<AppFolder, Problem> {
    let program = std::env::current_exe().map_err(|error| {
        Problem::Other(format!(
            "Windows would not say where this program is: {error}"
        ))
    })?;
    let from = program.parent().unwrap_or(&program).to_path_buf();
    match find(&from) {
        Some(root) => check(root),
        None => Err(Problem::NoAppFolder { looked_from: from }),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::fs;

    /// A fresh, empty folder for one test, removed when the test ends.
    struct Scratch(PathBuf);

    impl Scratch {
        fn new(name: &str) -> Self {
            let folder = std::env::temp_dir().join(format!(
                "household-window-test-{}-{name}",
                std::process::id()
            ));
            let _ = fs::remove_dir_all(&folder);
            fs::create_dir_all(&folder).unwrap();
            Scratch(folder)
        }

        fn file(&self, path: &str) {
            let file = self.0.join(path);
            fs::create_dir_all(file.parent().unwrap()).unwrap();
            fs::write(file, "").unwrap();
        }

        fn folder(&self, path: &str) -> PathBuf {
            let folder = self.0.join(path);
            fs::create_dir_all(&folder).unwrap();
            folder
        }
    }

    impl Drop for Scratch {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn finds_the_project_folder_from_deep_inside_it() {
        let scratch = Scratch::new("deep");
        scratch.file("pyproject.toml");
        scratch.folder("openspec");
        let deep = scratch.folder("window/src-tauri/target/release");
        assert_eq!(find(&deep), Some(scratch.0.clone()));
        assert_eq!(find(&scratch.0), Some(scratch.0.clone()));
    }

    #[test]
    fn needs_both_markers() {
        let scratch = Scratch::new("markers");
        scratch.file("only-pyproject/pyproject.toml");
        scratch.folder("only-openspec/openspec");
        assert_eq!(find(&scratch.0.join("only-pyproject")), None);
        assert_eq!(find(&scratch.0.join("only-openspec")), None);
    }

    #[test]
    fn says_which_part_is_missing() {
        let scratch = Scratch::new("parts");
        assert!(matches!(
            check(scratch.0.clone()),
            Err(Problem::NoEnginePython { .. })
        ));

        scratch.file(".venv/Scripts/python.exe");
        assert!(matches!(
            check(scratch.0.clone()),
            Err(Problem::NoBuiltScreen { .. })
        ));

        scratch.file("ui/dist/index.html");
        let found = check(scratch.0.clone()).ok().expect("both parts are there");
        assert_eq!(found.root, scratch.0);
        assert!(found.python.ends_with(".venv/Scripts/python.exe"));
    }
}
