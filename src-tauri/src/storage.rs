use chrono::{DateTime, Utc};
use serde::Serialize;
use std::cmp::Ordering;
use std::path::Path;
use tauri::command;
use tokio::fs;
use tauri::Error;

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Work {
    name: String,
    num_documents: usize,
    num_completed_documents: usize,
    time_updated: DateTime<Utc>,
}

#[command]
pub async fn load_works(
    storage_path: String,
    search_term: Option<String>,
    sort_by: Option<String>,
    sort_order: Option<String>,
) -> Result<Vec<Work>, Error> {
    let original_storage_path = Path::new(&storage_path);

    let mut dir_entries = fs::read_dir(original_storage_path)
        .await
        .map_err(|e| format!("Failed to read storage path '{storage_path}': {e}"))?;

    let mut entries = Vec::new();
    loop {
        match dir_entries.next_entry().await {
            Ok(Some(entry)) => entries.push(entry.path()),
            Ok(None) => break,
            Err(e) => return Err(format!("Failed to read storage path '{storage_path}': {e}")),
        }
    }

    let num_documents = entries.len();

    if let Some(term) = search_term.as_deref() {
        if !term.is_empty() {
            entries.retain(|path| {
                path.file_name()
                    .and_then(|n| n.to_str())
                    .map(|s| s.to_lowercase().contains(&term.to_lowercase()))
                    .unwrap_or(false)
            });
        }
    }

    let mut works = Vec::new();
    for path in entries {
        let name = path
            .file_name()
            .and_then(|n| n.to_str())
            .ok_or("Invalid path name")?
            .to_string();

        let work = Work {
            name,
            num_documents,
            num_completed_documents: 5,       // Replace with real logic
            time_updated: Utc::now(),         // Replace with real logic
        };

        works.push(work);
    }

    // Sort
    let sort_by = sort_by.unwrap_or_else(|| "name".to_string());
    let asc = sort_order.unwrap_or_else(|| "asc".to_string()) == "asc";

    works.sort_by(|a, b| {
        let ordering = match sort_by.as_str() {
            "name" => a.name.cmp(&b.name),
            "numDocuments" => a.num_documents.cmp(&b.num_documents),
            "numCompletedDocuments" => a.num_completed_documents.cmp(&b.num_completed_documents),
            "timeUpdated" => a.time_updated.cmp(&b.time_updated),
            _ => Ordering::Equal,
        };
        if asc { ordering } else { ordering.reverse() }
    });

    Ok(works)
}
