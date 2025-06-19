use chrono::{DateTime, Utc};
use serde::{Serialize, Deserialize};
use tauri::command;
use tokio::fs;

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Work {
    name: String,
    num_documents: usize,
    num_completed_documents: usize,
    time_updated: DateTime<Utc>,
}

#[derive(Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SortBy {
    Name,
    NumDocuments,
    NumCompletedDocuments,
    TimeUpdated,
}

#[derive(Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SortOrder {
    Asc,
    Desc,
}

#[command]
pub async fn load_works(
    storage_path: String,
    search_term: Option<String>,
    sort_by: Option<SortBy>,
    sort_order: Option<SortOrder>,
) -> Result<Vec<Work>, String> {
    let sort_by = sort_by.unwrap_or(SortBy::Name);
    let sort_order = sort_order.unwrap_or(SortOrder::Asc);

    let mut dir_entries = fs::read_dir(&storage_path)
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
            .ok_or(format!("Invalid prescription path: {path:?}"))?
            .to_string();

        let work = Work {
            name,
            num_documents,
            num_completed_documents: 100_000,   //  TODO: Replace with real logic
            time_updated: Utc::now(),         // TODO: Replace with real logic
        };

        works.push(work);
    }

    works.sort_by(|a, b| {
        let ordering = match sort_by {
            SortBy::NumDocuments => a.num_documents.cmp(&b.num_documents),
            SortBy::NumCompletedDocuments => a.num_completed_documents.cmp(&b.num_completed_documents),
            SortBy::TimeUpdated => a.time_updated.cmp(&b.time_updated),
            _ => a.name.cmp(&b.name),
        };
        match sort_order {
            SortOrder::Asc => ordering,
            SortOrder::Desc => ordering.reverse(),
        }
    });

    Ok(works)
}
