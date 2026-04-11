use reqwest::Client;
use serde::{Deserialize, Serialize};

pub async fn fetch_status(url: &str) -> Result<serde_json::Value, String> {
    let client = Client::new();
    let response = client
        .get(format!("{}/api/status", url))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    response.json().await.map_err(|e| e.to_string())
}

pub async fn toggle_agent(url: &str, enabled: bool) -> Result<(), String> {
    let client = Client::new();
    let response = client
        .post(format!("{}/api/toggle-agent", url))
        .json(&serde_json::json!({ "enabled": enabled }))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    response.bytes().await.map_err(|e| e.to_string())?;
    Ok(())
}

pub async fn fetch_contacts(url: &str) -> Result<Vec<serde_json::Value>, String> {
    let client = Client::new();
    let response = client
        .get(format!("{}/api/contacts", url))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    let contacts: Vec<serde_json::Value> = response.json().await.map_err(|e| e.to_string())?;
    Ok(contacts)
}

pub async fn fetch_calls(url: &str, limit: i32) -> Result<Vec<serde_json::Value>, String> {
    let client = Client::new();
    let response = client
        .get(format!("{}/api/calls?limit={}", limit))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    let calls: Vec<serde_json::Value> = response.json().await.map_err(|e| e.to_string())?;
    Ok(calls)
}

pub async fn fetch_messages(url: &str, limit: i32) -> Result<Vec<serde_json::Value>, String> {
    let client = Client::new();
    let response = client
        .get(format!("{}/api/messages?limit={}", limit))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    let messages: Vec<serde_json::Value> = response.json().await.map_err(|e| e.to_string())?;
    Ok(messages)
}

pub async fn add_contact(url: &str, name: &str, phone: &str, category: &str, notes: &str) -> Result<(), String> {
    let client = Client::new();
    let response = client
        .post(format!("{}/api/contacts", url))
        .json(&serde_json::json!({
            "name": name,
            "phone": phone,
            "category": category,
            "notes": notes
        }))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    response.bytes().await.map_err(|e| e.to_string())?;
    Ok(())
}

pub async fn delete_contact(url: &str, id: i32) -> Result<(), String> {
    let client = Client::new();
    let response = client
        .delete(format!("{}/api/contacts/{}", url, id))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    response.bytes().await.map_err(|e| e.to_string())?;
    Ok(())
}

pub async fn test_ai(url: &str, message: &str) -> Result<serde_json::Value, String> {
    let client = Client::new();
    let response = client
        .post(format!("{}/api/test-ai", url))
        .json(&serde_json::json!({
            "message": message,
            "type": "command"
        }))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    let result: serde_json::Value = response.json().await.map_err(|e| e.to_string())?;
    Ok(result)
}

pub async fn send_command(url: &str, command: &str) -> Result<serde_json::Value, String> {
    let client = Client::new();
    let response = client
        .post(format!("{}/api/chat", url))
        .json(&serde_json::json!({
            "message": command
        }))
        .send()
        .await
        .map_err(|e| e.to_string())?;

    let result: serde_json::Value = response.json().await.map_err(|e| e.to_string())?;
    Ok(result)
}
