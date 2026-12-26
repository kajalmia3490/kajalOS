//! KAJAL OS — `kajal-permd` Daemon Entrypoint (Phase 6)
#![forbid(unsafe_code)]

use std::os::unix::net::UnixListener;
use kajal_permd::{serve_single_connection, FlatpakBackend, PermissionManager};

fn main() {
    let sock_path = std::env::var("KAJAL_PERMD_SOCKET")
        .unwrap_or_else(|_| "/run/kajal-os/permd.sock".to_string());
    let _ = std::fs::remove_file(&sock_path);
    let listener = UnixListener::bind(&sock_path).expect("failed to bind permd Unix socket");
    let mut mgr = PermissionManager::new(FlatpakBackend);

    for stream in listener.incoming() {
        if let Ok(conn) = stream {
            let _ = serve_single_connection(&mut mgr, conn);
        }
    }
}
