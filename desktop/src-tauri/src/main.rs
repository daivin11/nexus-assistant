#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{io::{Read, Write}, net::TcpStream, path::PathBuf, process::{Child, Command, Stdio}, sync::Mutex, thread, time::Duration};
use tauri::Manager;

struct Backend(Mutex<Option<Child>>);
impl Backend {
    fn stop(&self) {
        if let Ok(mut guard) = self.0.lock() {
            if let Some(mut child) = guard.take() {
                if let Some(mut input) = child.stdin.take() { let _ = input.write_all(b"stop\n"); }
                for _ in 0..100 {
                    if matches!(child.try_wait(), Ok(Some(_))) { return; }
                    thread::sleep(Duration::from_millis(100));
                }
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}
impl Drop for Backend { fn drop(&mut self) { self.stop(); } }

fn ready(token: &str) -> bool {
    let Ok(mut stream) = TcpStream::connect_timeout(&"127.0.0.1:8000".parse().unwrap(), Duration::from_millis(300)) else { return false; };
    let _ = stream.set_read_timeout(Some(Duration::from_millis(500)));
    let _ = stream.set_write_timeout(Some(Duration::from_millis(500)));
    let request = format!("GET /api/system HTTP/1.1\r\nHost: 127.0.0.1:8000\r\nAuthorization: Bearer {}\r\nConnection: close\r\n\r\n", token);
    if stream.write_all(request.as_bytes()).is_err() { return false; }
    let mut bytes = [0u8; 64];
    let Ok(size) = stream.read(&mut bytes) else { return false; };
    String::from_utf8_lossy(&bytes[..size]).starts_with("HTTP/1.1 200")
}

fn main() {
    let app = tauri::Builder::default().setup(|app| {
        // Development prototype: explicit project-local interpreter, no PATH or shell.
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).parent().unwrap().parent().unwrap().to_path_buf();
        let token: String = rand::random::<[u8; 32]>().iter().map(|b| format!("{b:02x}")).collect();
        let mut command = Command::new(root.join(".venv/Scripts/python.exe"));
        command.arg(root.join("backend/run.py")).args(["--managed", "--no-browser"])
            .env("NEXUS_DESKTOP_TOKEN", &token).current_dir(&root)
            .stdin(Stdio::piped()).stdout(Stdio::null()).stderr(Stdio::null());
        #[cfg(windows)] {
            use std::os::windows::process::CommandExt;
            command.creation_flags(0x08000000); // CREATE_NO_WINDOW
        }
        let backend = Backend(Mutex::new(Some(command.spawn()?)));
        let mut connected = false;
        for _ in 0..40 {
            if ready(&token) { connected = true; break; }
            thread::sleep(Duration::from_millis(250));
        }
        if !connected { return Err("Backend local não iniciou. Verifique build, ambiente Python e porta 8000.".into()); }
        app.manage(backend);
        let url = format!("http://127.0.0.1:8000/#token={token}").parse()?;
        tauri::WebviewWindowBuilder::new(app, "main", tauri::WebviewUrl::External(url))
            .title("NEXUS — AI Desktop Assistant").inner_size(1440.0, 960.0)
            .min_inner_size(800.0, 600.0)
            .on_navigation(|url| url.scheme() == "http" && url.host_str() == Some("127.0.0.1") && url.port() == Some(8000))
            .build()?;
        Ok(())
    }).build(tauri::generate_context!()).expect("Não foi possível iniciar o protótipo NEXUS");
    app.run(|handle, event| {
        if let tauri::RunEvent::Exit = event { handle.state::<Backend>().stop(); }
    });
}
