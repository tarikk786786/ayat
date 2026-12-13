use serde::Serialize;
use std::path::Path;
use sysinfo::System;
use tauri::{
    menu::{Menu, MenuItem},
    tray::TrayIconBuilder,
    Manager, WindowEvent,
};

#[derive(Serialize)]
struct NativeSystemInfo {
    os_name: String,
    os_version: String,
    host_name: String,
    cpu_count: usize,
    total_memory_mb: u64,
    used_memory_mb: u64,
}

#[derive(Serialize)]
struct ShellStatus {
    id: String,
    name: String,
    installed: bool,
}

#[tauri::command]
fn get_native_system_info() -> NativeSystemInfo {
    let mut sys = System::new_all();
    sys.refresh_all();
    NativeSystemInfo {
        os_name: System::name().unwrap_or_else(|| "Windows".into()),
        os_version: System::os_version().unwrap_or_else(|| "Unknown".into()),
        host_name: System::host_name().unwrap_or_else(|| "localhost".into()),
        cpu_count: sys.cpus().len(),
        total_memory_mb: sys.total_memory() / (1024 * 1024),
        used_memory_mb: sys.used_memory() / (1024 * 1024),
    }
}

#[tauri::command]
fn check_installed_shells() -> Vec<ShellStatus> {
    vec![
        ShellStatus {
            id: "powershell".into(),
            name: "PowerShell".into(),
            installed: Path::new(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe").exists(),
        },
        ShellStatus {
            id: "cmd".into(),
            name: "Windows CMD".into(),
            installed: Path::new(r"C:\Windows\System32\cmd.exe").exists(),
        },
        ShellStatus {
            id: "wsl".into(),
            name: "WSL Ubuntu".into(),
            installed: Path::new(r"C:\Windows\System32\wsl.exe").exists(),
        },
        ShellStatus {
            id: "gitbash".into(),
            name: "Git Bash".into(),
            installed: Path::new(r"C:\Program Files\Git\bin\bash.exe").exists(),
        },
    ]
}

#[tauri::command]
fn set_window_always_on_top(window: tauri::Window, on_top: bool) -> Result<(), String> {
    window.set_always_on_top(on_top).map_err(|e| e.to_string())
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            let show_i = MenuItem::with_id(app, "show", "Show AYAT Command Center", true, None::<&str>)?;
            let hide_i = MenuItem::with_id(app, "hide", "Minimize to Tray", true, None::<&str>)?;
            let quit_i = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&show_i, &hide_i, &quit_i])?;

            if let Some(icon) = app.default_window_icon().cloned() {
                TrayIconBuilder::new()
                    .icon(icon)
                    .menu(&menu)
                    .on_menu_event(|app, event| match event.id.as_ref() {
                        "show" => {
                            if let Some(w) = app.get_webview_window("main") {
                                let _ = w.show();
                                let _ = w.set_focus();
                            }
                        }
                        "hide" => {
                            if let Some(w) = app.get_webview_window("main") {
                                let _ = w.hide();
                            }
                        }
                        "quit" => {
                            app.exit(0);
                        }
                        _ => {}
                    })
                    .build(app)?;
            }
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                // Minimize to tray instead of abrupt exit when tray is active
                let _ = window.hide();
                api.prevent_close();
            }
        })
        .invoke_handler(tauri::generate_handler![
            get_native_system_info,
            check_installed_shells,
            set_window_always_on_top
        ])
        .run(tauri::generate_context!())
        .expect("error while running AYAT Command Center");
}
