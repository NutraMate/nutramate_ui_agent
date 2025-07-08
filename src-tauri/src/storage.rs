use anyhow::{anyhow, Error};
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use std::{cmp::max, path::Path};
use tauri::command;
use tokio::fs;

const AUTOMATION_PROGRESS_FILE_NAME: &str = "automation_flow_config.yml";

#[command]
pub async fn get_prescription_paths(work_path: String) -> Result<Vec<String>, String> {
    let mut read_prescription = fs::read_dir(&work_path)
        .await
        .map_err(|e| format!("Failed to read work path '{work_path}': {e}"))?;

    let mut paths_with_keys = Vec::new();
    loop {
        match read_prescription.next_entry().await {
            Ok(Some(entry)) => {
                let path = entry.path();
                if path.is_dir() {
                    paths_with_keys.push((
                        path,
                        entry
                            .metadata()
                            .await
                            .map_err(|e| {
                                format!("Failed to read metadata for prescription path: {e}")
                            })?
                            .created()
                            .map_err(|e| {
                                format!("Failed to read creation time for prescription path: {e}")
                            })?,
                    ));
                }
            }
            Ok(None) => break,
            Err(e) => return Err(format!("Failed to read work path '{work_path}': {e}")),
        }
    }

    paths_with_keys.sort_by_key(|p| p.1);

    Ok(paths_with_keys
        .into_iter()
        .map(|p| p.0.to_string_lossy().to_string())
        .collect())
}

#[derive(Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Work {
    name: String,
    num_prescriptions: usize,
    num_completed_prescriptions: usize,
    time_updated: DateTime<Utc>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
pub enum SortBy {
    Name,
    NumPrescriptions,
    NumCompletedPrescriptions,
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

    let mut read_work = fs::read_dir(&storage_path)
        .await
        .map_err(|e| format!("Failed to read storage path '{storage_path}': {e}"))?;

    let mut work_paths = Vec::new();
    loop {
        match read_work.next_entry().await {
            Ok(Some(entry)) => work_paths.push(entry.path()),
            Ok(None) => break,
            Err(e) => return Err(format!("Failed to read storage path '{storage_path}': {e}")),
        }
    }

    if let Some(term) = search_term.as_deref() {
        if !term.is_empty() {
            work_paths.retain(|path| {
                path.file_name()
                    .and_then(|n| n.to_str())
                    .map(|s| s.to_lowercase().contains(&term.to_lowercase()))
                    .unwrap_or(false)
            });
        }
    }

    let mut works = Vec::new();
    for path in work_paths {
        works.push(load_work(&path).await.map_err(|e| e.to_string())?);
    }

    works.sort_by(|a, b| {
        let ordering = match sort_by {
            SortBy::NumPrescriptions => a.num_prescriptions.cmp(&b.num_prescriptions),
            SortBy::NumCompletedPrescriptions => a
                .num_completed_prescriptions
                .cmp(&b.num_completed_prescriptions),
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

async fn load_work(work_path: &Path) -> Result<Work, Error> {
    #[derive(Debug, Deserialize)]
    struct Progress {
        doc_status: bool,
    }

    let name = work_path
        .file_name()
        .and_then(|n| n.to_str())
        .ok_or(anyhow!("Invalid prescription path: {work_path:?}"))?
        .to_string();

    let mut read_dir = fs::read_dir(work_path).await?;
    let mut num_prescriptions = 0;
    let mut num_completed_prescriptions = 0;
    let mut time_updated = fs::metadata(work_path).await?.modified()?;

    while let Some(entry) = read_dir.next_entry().await? {
        num_prescriptions += 1;
        time_updated = max(time_updated, entry.metadata().await?.modified()?);

        let mut prescription_path = entry.path();
        prescription_path.push(AUTOMATION_PROGRESS_FILE_NAME);

        if let Ok(s) = fs::read_to_string(prescription_path).await {
            let progress = serde_yaml::from_str::<Progress>(&s)?;
            if progress.doc_status {
                num_completed_prescriptions += 1;
            }
        }
    }

    Ok(Work {
        name,
        num_prescriptions,
        num_completed_prescriptions,
        time_updated: DateTime::from(time_updated),
    })
}
