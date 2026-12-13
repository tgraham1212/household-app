//! The browser part keeps nothing that is typed into the app's screens
//! (requirement 2.12).
//!
//! Left to itself the browser part (Microsoft's WebView2) records what is
//! typed into forms, to offer it again later. It writes that record to a file
//! of its own, outside the profile and not encrypted with it. A recovery key
//! typed into the reset screen was found there in plain text, and so was a
//! short fingerprint of each password, even though the screens ask for
//! nothing to be remembered. So both of its form memories are switched off
//! here: saved passwords, and "autofill". `tests/test_window_e2e.py` types
//! into the real window and fails if a typed value comes back.

use std::sync::mpsc;
use std::time::Duration;

use tauri::WebviewWindow;
use webview2_com::Microsoft::Web::WebView2::Win32::ICoreWebView2Settings4;
use windows_core::Interface;

/// Switch off both form memories for a window. An error means they may still
/// be on, and the caller must not go on showing the window.
#[allow(unsafe_code)]
pub fn remember_nothing(window: &WebviewWindow) -> Result<(), String> {
    let (report, outcome) = mpsc::channel();
    let asked = window.with_webview(move |webview| {
        let switch_off = || -> windows_core::Result<()> {
            // SAFETY: these are calls into WebView2 through the handle Tauri
            // gives for this window, made on the thread that owns it. Nothing
            // but two fixed values is passed.
            unsafe {
                let settings = webview
                    .controller()
                    .CoreWebView2()?
                    .Settings()?
                    .cast::<ICoreWebView2Settings4>()?;
                settings.SetIsPasswordAutosaveEnabled(false)?;
                settings.SetIsGeneralAutofillEnabled(false)?;
            }
            Ok(())
        };
        let _ = report.send(switch_off().map_err(|error| error.to_string()));
    });
    asked.map_err(|error| error.to_string())?;
    outcome
        .recv_timeout(Duration::from_secs(5))
        .map_err(|_| "The browser part did not take the setting in 5 seconds.".to_string())?
}
