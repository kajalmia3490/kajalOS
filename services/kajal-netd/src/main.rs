//! KAJAL OS — `kajal-netd` Daemon Entrypoint (Phase 7)
#![forbid(unsafe_code)]

use std::io::{BufRead, BufReader, Write};
use std::os::unix::net::UnixListener;
use kajal_netd::{NetworkSecurityManager, NftCliBackend, MAX_IPC_LINE_BYTES};

fn main() {
    let sock_path = std::env::var("KAJAL_NETD_SOCKET")
        .unwrap_or_else(|_| "/run/kajal-os/netd.sock".to_string());
    let _ = std::fs::remove_file(&sock_path);
    let listener = UnixListener::bind(&sock_path).expect("failed to bind netd Unix socket");
    let mut mgr = NetworkSecurityManager::new(NftCliBackend);

    for stream in listener.incoming().flatten() {
        if let Ok(cloned) = stream.try_clone() {
            let mut reader = BufReader::new(cloned);
            let mut writer = stream;
            let mut line = String::new();
            if let Ok(n) = reader.read_line(&mut line) {
                let resp = if n > MAX_IPC_LINE_BYTES {
                    "ERR frame_too_large".to_string()
                } else {
                    mgr.handle_ipc_line(&line)
                };
                let _ = writeln!(writer, "{resp}");
            }
        }
    }
}
