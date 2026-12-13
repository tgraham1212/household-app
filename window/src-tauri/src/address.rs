//! Which addresses the window may show (requirement 5.15).

use tauri::Url;

/// The one host the window ever talks to: this PC.
pub const THIS_PC: &str = "127.0.0.1";

/// True only for a page of the engine this window program started: plain
/// `http`, on this PC, on the port chosen at this start.
pub fn is_engine_address(url: &Url, port: u16) -> bool {
    url.scheme() == "http"
        && url.host_str() == Some(THIS_PC)
        && url.port_or_known_default() == Some(port)
        && url.username().is_empty()
        && url.password().is_none()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn allowed(address: &str) -> bool {
        is_engine_address(&Url::parse(address).unwrap(), 50123)
    }

    #[test]
    fn this_starts_engine_is_allowed() {
        assert!(allowed("http://127.0.0.1:50123/"));
        assert!(allowed("http://127.0.0.1:50123/enter?key=abc"));
        assert!(allowed("http://127.0.0.1:50123/assets/index.js#top"));
    }

    #[test]
    fn another_port_on_this_pc_is_refused() {
        assert!(!allowed("http://127.0.0.1:8321/"));
        assert!(!allowed("http://127.0.0.1/"));
    }

    #[test]
    fn another_name_for_this_pc_is_refused() {
        assert!(!allowed("http://localhost:50123/"));
        assert!(!allowed("http://127.0.0.2:50123/"));
        assert!(!allowed("http://[::1]:50123/"));
    }

    #[test]
    fn an_outside_address_is_refused() {
        assert!(!allowed("https://example.invalid/"));
        assert!(!allowed("http://example.invalid:50123/"));
        assert!(!allowed("https://127.0.0.1:50123/"));
    }

    #[test]
    fn an_address_dressed_up_as_the_engine_is_refused() {
        assert!(!allowed("http://127.0.0.1:50123@example.invalid/"));
        assert!(!allowed("http://user@127.0.0.1:50123/"));
        assert!(!allowed("http://127.0.0.1.example.invalid:50123/"));
    }

    #[test]
    fn an_address_that_is_not_a_web_page_is_refused() {
        assert!(!allowed("file:///C:/Windows/win.ini"));
        assert!(!allowed("about:blank"));
        assert!(!allowed("data:text/html,hello"));
        assert!(!allowed("javascript:alert(1)"));
    }
}
