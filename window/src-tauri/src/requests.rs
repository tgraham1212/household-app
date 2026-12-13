//! Every request the browser part makes for a page goes to this start's engine, or nowhere.
//!
//! Refusing a navigation (the rule in main.rs) keeps the window on the
//! engine's pages. It does not keep the request itself from being sent:
//! WebView2 may send it while the window program is still deciding, as
//! Microsoft's documentation of that rule says. So this second rule sits in
//! front of every request made for a page (pages, scripts, pictures, data) and
//! answers each one that is not for the engine with "403 Refused" on the
//! spot. A refused request never reaches the network (requirement 5.15).

use std::sync::mpsc;
use std::time::Duration;

use tauri::{Url, WebviewWindow};
use webview2_com::Microsoft::Web::WebView2::Win32::{
    ICoreWebView2_22, COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL,
    COREWEBVIEW2_WEB_RESOURCE_REQUEST_SOURCE_KINDS_ALL,
};
use webview2_com::{take_pwstr, WebResourceRequestedEventHandler};
use windows_core::{w, Interface, PWSTR};

use crate::address::is_engine_address;

/// Kinds of address that are content already inside the page, and send nothing.
const INSIDE_THE_PAGE: [&str; 3] = ["about", "blob", "data"];

/// True when the browser part may make this request.
pub fn may_request(address: &str, port: u16) -> bool {
    match Url::parse(address) {
        Ok(url) => INSIDE_THE_PAGE.contains(&url.scheme()) || is_engine_address(&url, port),
        Err(_) => false,
    }
}

/// Put the rule in place for a window. An error means the rule is not in
/// place, and the caller must not go on showing the window.
#[allow(unsafe_code)]
pub fn only_to_the_engine(window: &WebviewWindow, port: u16) -> Result<(), String> {
    let (report, outcome) = mpsc::channel();
    let asked = window.with_webview(move |webview| {
        let set_up = || -> windows_core::Result<()> {
            // SAFETY: these are calls into WebView2 through the handles Tauri
            // gives for this window, made on the thread that owns them. The
            // texts passed are constants, and the address WebView2 hands back
            // is copied and freed by `take_pwstr`.
            unsafe {
                let browser = webview.controller().CoreWebView2()?;
                let environment = webview.environment();
                // Ask to see every request, whatever it is for and whoever
                // in the page makes it (the page itself, or a worker it starts).
                match browser.cast::<ICoreWebView2_22>() {
                    Ok(newer) => newer.AddWebResourceRequestedFilterWithRequestSourceKinds(
                        w!("*"),
                        COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL,
                        COREWEBVIEW2_WEB_RESOURCE_REQUEST_SOURCE_KINDS_ALL,
                    )?,
                    Err(_) => browser.AddWebResourceRequestedFilter(
                        w!("*"),
                        COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL,
                    )?,
                }
                let mut registration = 0i64;
                browser.add_WebResourceRequested(
                    &WebResourceRequestedEventHandler::create(Box::new(move |_, request| {
                        let Some(request) = request else {
                            return Ok(());
                        };
                        let mut address = PWSTR::null();
                        request.Request()?.Uri(&mut address)?;
                        if !may_request(&take_pwstr(address), port) {
                            let refusal = environment.CreateWebResourceResponse(
                                None,
                                403,
                                w!("Refused"),
                                w!("Content-Type: text/plain"),
                            )?;
                            request.SetResponse(&refusal)?;
                        }
                        Ok(())
                    })),
                    &mut registration,
                )?;
            }
            Ok(())
        };
        let _ = report.send(set_up().map_err(|error| error.to_string()));
    });
    asked.map_err(|error| error.to_string())?;
    outcome
        .recv_timeout(Duration::from_secs(5))
        .map_err(|_| "The browser part did not take the rule in 5 seconds.".to_string())?
}

#[cfg(test)]
mod tests {
    use super::*;

    const PORT: u16 = 50123;

    #[test]
    fn requests_to_this_starts_engine_are_made() {
        assert!(may_request("http://127.0.0.1:50123/", PORT));
        assert!(may_request("http://127.0.0.1:50123/api/status", PORT));
        assert!(may_request("http://127.0.0.1:50123/assets/index.js", PORT));
    }

    #[test]
    fn content_already_inside_the_page_is_allowed() {
        assert!(may_request("data:font/woff2;base64,AAAA", PORT));
        assert!(may_request("blob:http://127.0.0.1:50123/1b2c", PORT));
        assert!(may_request("about:blank", PORT));
    }

    #[test]
    fn requests_to_anywhere_else_are_refused() {
        // Another program on this PC, which would also be sent the session cookie.
        assert!(!may_request("http://127.0.0.1:8321/", PORT));
        assert!(!may_request("http://localhost:50123/", PORT));
        // Outside addresses, by name and by number.
        assert!(!may_request("https://example.invalid/?figures=1", PORT));
        assert!(!may_request("http://203.0.113.7/", PORT));
        // Tauri's own addresses for built-in pages and for calls from a page.
        assert!(!may_request("http://tauri.localhost/", PORT));
        assert!(!may_request(
            "http://ipc.localhost/plugin%3Aapp%7Cversion",
            PORT
        ));
        // Other ways of talking, and files on this PC.
        assert!(!may_request("ws://127.0.0.1:50123/", PORT));
        assert!(!may_request("https://127.0.0.1:50123/", PORT));
        assert!(!may_request("file:///C:/Windows/win.ini", PORT));
        assert!(!may_request("not an address", PORT));
    }
}
