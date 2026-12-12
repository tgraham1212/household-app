//! What the browser part (Microsoft's WebView2) is told at its start, so that
//! it opens no connection of its own to an address outside this PC
//! (requirement 2.10).
//!
//! Left to itself the browser part contacts Microsoft at a start: its
//! configuration service, its sign-in library and its component updater. The
//! app needs none of them, because the window shows the engine's pages and
//! nothing else. What each switch stops, and how that was found, is in
//! docs/desktop-window.md. `tests/test_window_e2e.py` watches real starts and
//! fails when a connection comes back.

/// The switches, in the order they are given to the browser part.
const PARTS: [&str; 5] = [
    // Features switched off. The first three are Tauri's own defaults, which
    // giving any switches replaces, so they are repeated here. The last two
    // keep Microsoft's sign-in library from loading: with either left on, it
    // loads at an everyday start and connects to Microsoft's Office servers.
    "--disable-features=msWebOOUI,msPdfOOUI,msSmartScreenProtection,msOneAuthWAM,msForceOneAuthWAM",
    // No requests of the browser's own: among them the one to Microsoft's
    // configuration service at a start.
    "--disable-background-networking",
    // No check for updates of the browser's built-in parts, a minute in.
    "--disable-component-update",
    // No search of the local network for a proxy.
    "--no-proxy-server",
    // Every site name fails to resolve, so nothing reached by name can be
    // connected to. The engine is reached by its number, 127.0.0.1.
    "--host-resolver-rules=\"MAP * ~NOTFOUND, EXCLUDE 127.0.0.1\"",
];

/// The switches as the one line WebView2 takes.
pub fn switches() -> String {
    PARTS.join(" ")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::address::THIS_PC;

    #[test]
    fn tauris_own_defaults_are_kept() {
        let line = switches();
        for feature in ["msWebOOUI", "msPdfOOUI", "msSmartScreenProtection"] {
            assert!(
                line.contains(feature),
                "{feature} is no longer switched off"
            );
        }
    }

    #[test]
    fn the_sign_in_library_is_switched_off_both_ways() {
        let line = switches();
        assert!(line.contains("msOneAuthWAM"));
        assert!(line.contains("msForceOneAuthWAM"));
    }

    #[test]
    fn features_are_switched_off_in_one_place() {
        // The browser part reads only the last `--disable-features` it is given.
        assert_eq!(switches().matches("--disable-features=").count(), 1);
    }

    #[test]
    fn only_this_pc_is_left_out_of_the_name_rule() {
        let rule = format!("--host-resolver-rules=\"MAP * ~NOTFOUND, EXCLUDE {THIS_PC}\"");
        assert!(switches().contains(&rule));
        assert_eq!(switches().matches("EXCLUDE").count(), 1);
    }
}
