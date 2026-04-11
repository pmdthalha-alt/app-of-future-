#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::{Deserialize, Serialize};
use std::sync::Mutex;
use tauri::{
    image::Image,
    menu::{Menu, MenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
    AppHandle, Manager, State,
};

mod api;

#[derive(Default)]
pub struct AppState {
    pub aria_url: Mutex<String>,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct AriaStatus {
    pub status: String,
    pub agent_enabled: bool,
    pub mode: String,
    pub stats: Stats,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Stats {
    pub calls_total: i32,
    pub messages_total: i32,
    pub contacts_total: i32,
    pub blocked_calls: i32,
    pub blocked_messages: i32,
    pub emergencies: i32,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Contact {
    pub id: i32,
    pub name: String,
    pub phone: String,
    pub category: String,
    pub notes: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Call {
    pub id: i32,
    pub caller_number: String,
    pub caller_name: String,
    pub status: String,
    pub started_at: String,
    pub ai_summary: String,
    pub blocked: bool,
    pub emergency: bool,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Message {
    pub id: i32,
    pub sender_number: String,
    pub sender_name: String,
    pub body: String,
    pub ai_reply: String,
    pub classification: String,
    pub created_at: String,
    pub blocked: bool,
    pub emergency: bool,
}

fn create_tray_menu(app: &AppHandle) -> tauri::Result<Menu<tauri::Wry>> {
    let show = MenuItem::with_id(app, "show", "Show ARIA", true, None::<&str>)?;
    let toggle = MenuItem::with_id(app, "toggle", "Toggle Agent", true, None::<&str>)?;
    let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;

    Menu::with_items(app, &[&show, &toggle, &quit])
}

fn setup_tray(app: &AppHandle) -> tauri::Result<()> {
    let menu = create_tray_menu(app)?;

    let _tray = TrayIconBuilder::new()
        .icon(Image::from_bytes(include_bytes!("../icons/icon.png")).unwrap_or_else(|_| {
            Image::new(&[0u8; 4], 1, 1)
        }))
        .menu(&menu)
        .menu_on_left_click(false)
        .on_menu_event(|app, event| match event.id.as_ref() {
            "show" => {
                if let Some(window) = app.get_webview_window("main") {
                    let _ = window.show();
                    let _ = window.set_focus();
                }
            }
            "toggle" => {
                let state: State<AppState> = app.state();
                let url = state.aria_url.lock().unwrap().clone();
                if let Ok(response) = reqwest::blocking::post(format!("{}/api/toggle-agent", url))
                    .json()
                    .send()
                {
                    let _ = response;
                }
            }
            "quit" => {
                app.exit(0);
            }
            _ => {}
        })
        .on_tray_icon_event(|tray, event| {
            if let TrayIconEvent::Click {
                button: MouseButton::Left,
                button_state: MouseButtonState::Up,
                ..
            } = event
            {
                let app = tray.app_handle();
                if let Some(window) = app.get_webview_window("main") {
                    let _ = window.show();
                    let _ = window.set_focus();
                }
            }
        })
        .build(app)?;

    Ok(())
}

#[tauri::command]
async fn get_status(url: String) -> Result<AriaStatus, String> {
    api::fetch_status(&url).await
}

#[tauri::command]
async fn toggle_agent(url: String, enabled: bool) -> Result<(), String> {
    api::toggle_agent(&url, enabled).await
}

#[tauri::command]
async fn get_contacts(url: String) -> Result<Vec<Contact>, String> {
    api::fetch_contacts(&url).await
}

#[tauri::command]
async fn get_calls(url: String, limit: i32) -> Result<Vec<Call>, String> {
    api::fetch_calls(&url, limit).await
}

#[tauri::command]
async fn get_messages(url: String, limit: i32) -> Result<Vec<Message>, String> {
    api::fetch_messages(&url, limit).await
}

#[tauri::command]
async fn add_contact(url: String, name: String, phone: String, category: String, notes: String) -> Result<(), String> {
    api::add_contact(&url, &name, &phone, &category, &notes).await
}

#[tauri::command]
async fn delete_contact(url: String, id: i32) -> Result<(), String> {
    api::delete_contact(&url, id).await
}

#[tauri::command]
async fn test_ai(url: String, message: String) -> Result<serde_json::Value, String> {
    api::test_ai(&url, &message).await
}

#[tauri::command]
async fn send_command(url: String, command: String) -> Result<serde_json::Value, String> {
    api::send_command(&url, &command).await
}

#[tauri::command]
fn set_aria_url(state: State<AppState>, url: String) {
    let mut aria_url = state.aria_url.lock().unwrap();
    *aria_url = url;
}

#[tauri::command]
fn get_aria_url(state: State<AppState>) -> String {
    state.aria_url.lock().unwrap().clone()
}

fn main() {
    env_logger::init();

    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_notification::init())
        .manage(AppState::default())
        .invoke_handler(tauri::generate_handler![
            get_status,
            toggle_agent,
            get_contacts,
            get_calls,
            get_messages,
            add_contact,
            delete_contact,
            test_ai,
            send_command,
            set_aria_url,
            get_aria_url,
        ])
        .setup(|app| {
            let state: State<AppState> = app.state();
            let mut aria_url = state.aria_url.lock().unwrap();
            *aria_url = "http://localhost:5000".to_string();
            drop(aria_url);

            setup_tray(app.handle())?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
