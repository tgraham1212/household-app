//! The window the Household app opens in.
//!
//! It starts the engine, waits until the engine answers, and shows the screen
//! the engine serves in one window. It gives the page inside that window no
//! access to this PC: it registers no commands and grants no permissions.
//! See docs/desktop-window.md.

// No console window behind the app.
#![windows_subsystem = "windows"]

mod address;
mod app_folder;
mod browser;
mod engine;
mod forms;
mod message;
mod requests;

use std::path::PathBuf;

use message::Problem;
use tauri::webview::NewWindowResponse;
use tauri::{Manager, WebviewUrl, WebviewWindowBuilder};

const WINDOW: &str = "main";
/// The app's existing setting for where its data lives. When it is set, the
/// browser part's working files go inside that folder too.
const DATA_DIR_SETTING: &str = "HOUSEHOLD_DATA_DIR";

fn main() {
    let ran = tauri::Builder::default()
        // First, so that a second copy hands over before it starts anything (requirement 5.14).
        .plugin(tauri_plugin_single_instance::init(
            |app, _arguments, _folder| bring_forward(app),
        ))
        // Remembers the window's size and position (requirement 5.17).
        .plugin(tauri_plugin_window_state::Builder::default().build())
        .setup(|app| {
            if let Err(problem) = open(app) {
                message::show(&problem.text());
                std::process::exit(1);
            }
            Ok(())
        })
        .run(tauri::generate_context!());

    if let Err(error) = ran {
        message::show(&Problem::Other(error.to_string()).text());
        std::process::exit(1);
    }
}

/// Start the engine and open the one window on it.
fn open(app: &mut tauri::App) -> Result<(), Problem> {
    // Before anything is started, so that everything started is covered.
    let job = engine::end_everything_with_this_program().map_err(Problem::Other)?;
    app.manage(job);

    let folder = app_folder::locate()?;
    let engine = engine::start(&folder)?;
    let port = engine.port;

    let entrance = engine
        .entrance()
        .parse()
        .map_err(|error| Problem::Other(format!("The engine's address is not usable: {error}")))?;
    let mut window = WebviewWindowBuilder::new(app, WINDOW, WebviewUrl::External(entrance))
        .title("Household")
        .inner_size(1280.0, 800.0)
        .min_inner_size(1100.0, 700.0)
        .theme(Some(tauri::Theme::Dark))
        // Hidden until it has been put where it was last left and its request
        // rule is in place; shown below.
        .visible(false)
        // The browser part makes no connection of its own (requirement 2.10).
        .additional_browser_args(&browser::switches())
        // The window shows this start's engine and nothing else (requirement 5.15).
        .on_navigation(move |url| address::is_engine_address(url, port))
        .on_new_window(|_url, _features| NewWindowResponse::Deny);
    if let Some(data) = std::env::var_os(DATA_DIR_SETTING) {
        window = window.data_directory(PathBuf::from(data).join("window"));
    }
    let window = window
        .build()
        .map_err(|error| Problem::Other(format!("Windows would not open the window: {error}")))?;
    // And it asks this start's engine for things, and nobody else (requirement 5.15).
    requests::only_to_the_engine(&window, port).map_err(|error| {
        Problem::Other(format!(
            "The window could not be limited to the engine's address: {error}"
        ))
    })?;
    // And it keeps nothing that is typed into the screens (requirement 2.12).
    forms::remember_nothing(&window).map_err(|error| {
        Problem::Other(format!(
            "The window could not be told to forget what is typed: {error}"
        ))
    })?;
    window
        .show()
        .map_err(|error| Problem::Other(format!("Windows would not show the window: {error}")))?;
    let _ = window.set_focus();

    engine.watch();
    Ok(())
}

/// A second copy was started: show the window that is already open.
fn bring_forward(app: &tauri::AppHandle) {
    if let Some(window) = app.get_webview_window(WINDOW) {
        let _ = window.unminimize();
        let _ = window.show();
        let _ = window.set_focus();
    }
}
