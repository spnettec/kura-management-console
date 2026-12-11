use anyhow::{Context, Result, ensure};
use sha2::{Digest, Sha256};
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime};
use uuid::Uuid;
use yofc_management_protocol::{MAX_DEPLOYMENT_PACKAGE_BYTES, MAX_SOFTWARE_PACKAGE_BYTES};

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct StoredArtifact {
    pub artifact_id: String,
    pub filename: String,
    pub size_bytes: u64,
    pub sha256: String,
}

pub(crate) fn valid_filename(filename: &str) -> bool {
    valid_ext_filename(filename, ".dp")
}

pub(crate) fn valid_deb_filename(filename: &str) -> bool {
    valid_ext_filename(filename, ".deb")
}

fn valid_ext_filename(filename: &str, ext: &str) -> bool {
    !filename.is_empty()
        && filename.len() <= 255
        && filename.ends_with(ext)
        && !filename.contains('/')
        && !filename.contains('\\')
        && !filename.contains("..")
        && !filename.chars().any(char::is_control)
}

fn artifact_dir(state_dir: &Path) -> PathBuf {
    state_dir.join("artifacts")
}

fn artifact_path_ext(state_dir: &Path, artifact_id: &str, ext: &str) -> Result<PathBuf> {
    let parsed = Uuid::parse_str(artifact_id).context("INVALID_ARGUMENT")?;
    ensure!(parsed.to_string() == artifact_id, "INVALID_ARGUMENT");
    Ok(artifact_dir(state_dir).join(format!("{artifact_id}{ext}")))
}

fn artifact_path(state_dir: &Path, artifact_id: &str) -> Result<PathBuf> {
    artifact_path_ext(state_dir, artifact_id, ".dp")
}

pub(crate) fn store_deb(state_dir: &Path, filename: &str, bytes: &[u8]) -> Result<StoredArtifact> {
    ensure!(valid_deb_filename(filename), "INVALID_ARGUMENT");
    let size_bytes = bytes.len() as u64;
    ensure!(
        size_bytes > 0 && size_bytes <= MAX_SOFTWARE_PACKAGE_BYTES,
        "RESOURCE_EXHAUSTED"
    );
    ensure!(
        bytes.len() >= 8 && &bytes[..8] == b"!<arch>\n",
        "INVALID_ARGUMENT"
    );
    store_raw(state_dir, filename, ".deb", bytes)
}

pub(crate) async fn open_deb(state_dir: &Path, artifact_id: &str) -> Result<tokio::fs::File> {
    let path = artifact_path_ext(state_dir, artifact_id, ".deb")?;
    tokio::fs::File::open(&path)
        .await
        .with_context(|| "NOT_FOUND")
}

fn store_raw(state_dir: &Path, filename: &str, ext: &str, bytes: &[u8]) -> Result<StoredArtifact> {
    let dir = artifact_dir(state_dir);
    std::fs::create_dir_all(&dir)?;
    std::fs::set_permissions(&dir, std::fs::Permissions::from_mode(0o700))?;

    let artifact_id = Uuid::new_v4().to_string();
    let final_path = dir.join(format!("{artifact_id}{ext}"));
    let tmp_path = dir.join(format!(".{artifact_id}.tmp"));
    std::fs::write(&tmp_path, bytes)?;
    std::fs::set_permissions(&tmp_path, std::fs::Permissions::from_mode(0o600))?;
    if let Err(err) = std::fs::rename(&tmp_path, &final_path) {
        let _ = std::fs::remove_file(&tmp_path);
        return Err(err.into());
    }

    let sha256 = hex::encode(Sha256::digest(bytes));
    Ok(StoredArtifact {
        artifact_id,
        filename: filename.to_string(),
        size_bytes: bytes.len() as u64,
        sha256,
    })
}

pub(crate) fn store(state_dir: &Path, filename: &str, bytes: &[u8]) -> Result<StoredArtifact> {
    ensure!(valid_filename(filename), "INVALID_ARGUMENT");
    let size_bytes = bytes.len() as u64;
    ensure!(
        size_bytes > 0 && size_bytes <= MAX_DEPLOYMENT_PACKAGE_BYTES,
        "RESOURCE_EXHAUSTED"
    );
    ensure!(
        bytes.len() >= 4 && &bytes[..4] == b"PK\x03\x04",
        "INVALID_ARGUMENT"
    );

    let dir = artifact_dir(state_dir);
    std::fs::create_dir_all(&dir)?;
    std::fs::set_permissions(&dir, std::fs::Permissions::from_mode(0o700))?;

    let artifact_id = Uuid::new_v4().to_string();
    let final_path = dir.join(format!("{artifact_id}.dp"));
    let tmp_path = dir.join(format!(".{artifact_id}.tmp"));
    std::fs::write(&tmp_path, bytes)?;
    std::fs::set_permissions(&tmp_path, std::fs::Permissions::from_mode(0o600))?;
    if let Err(err) = std::fs::rename(&tmp_path, &final_path) {
        let _ = std::fs::remove_file(&tmp_path);
        return Err(err.into());
    }

    let sha256 = hex::encode(Sha256::digest(bytes));
    Ok(StoredArtifact {
        artifact_id,
        filename: filename.to_string(),
        size_bytes,
        sha256,
    })
}

pub(crate) async fn open(state_dir: &Path, artifact_id: &str) -> Result<tokio::fs::File> {
    let path = artifact_path(state_dir, artifact_id)?;
    tokio::fs::File::open(&path)
        .await
        .with_context(|| "NOT_FOUND")
}

pub(crate) fn prune(state_dir: &Path, max_age: Duration) {
    let dir = artifact_dir(state_dir);
    let Ok(entries) = std::fs::read_dir(dir) else {
        return;
    };
    let now = SystemTime::now();
    for entry in entries.flatten() {
        let path = entry.path();
        let Ok(meta) = entry.metadata() else {
            continue;
        };
        if !meta.is_file() {
            continue;
        }
        let Ok(modified) = meta.modified() else {
            continue;
        };
        if now.duration_since(modified).unwrap_or_default() >= max_age {
            let _ = std::fs::remove_file(path);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn stores_valid_dp_and_rejects_bad_inputs() {
        let dir = tempfile::tempdir().unwrap();
        let payload = b"PK\x03\x04hello-dp-content";
        let stored = store(dir.path(), "app.dp", payload).unwrap();
        assert_eq!(stored.filename, "app.dp");
        assert_eq!(stored.size_bytes, payload.len() as u64);
        assert_eq!(stored.sha256.len(), 64);

        let file = open(dir.path(), &stored.artifact_id).await.unwrap();
        assert_eq!(file.metadata().await.unwrap().len(), payload.len() as u64);

        assert!(store(dir.path(), "../escape.dp", payload).is_err());
        assert!(store(dir.path(), "app.jar", payload).is_err());
        assert!(store(dir.path(), "app.dp", b"not-a-zip").is_err());
        assert!(open(dir.path(), "../escape").await.is_err());
    }
}
