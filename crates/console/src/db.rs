use anyhow::{Context, Result, ensure};
use chrono::{DateTime, SecondsFormat, Utc};
use serde_json::Value;
use sqlx::{
    PgPool, Row, SqlitePool,
    postgres::{PgPoolOptions, PgRow},
    sqlite::{SqliteConnectOptions, SqliteJournalMode, SqlitePoolOptions, SqliteRow, SqliteSynchronous},
};
use std::{
    borrow::Cow,
    path::{Path, PathBuf},
    str::FromStr,
    time::Duration,
};
use uuid::Uuid;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DbKind {
    Sqlite,
    Postgres,
}

impl DbKind {
    pub fn from_url(url: &str) -> Result<Self> {
        let trimmed = url.trim();
        if trimmed.starts_with("sqlite://") || trimmed.starts_with("sqlite:") {
            Ok(Self::Sqlite)
        } else if trimmed.starts_with("postgres://") || trimmed.starts_with("postgresql://") {
            Ok(Self::Postgres)
        } else {
            anyhow::bail!("unsupported database URL scheme; expected sqlite:// or postgres://")
        }
    }
}

pub fn default_sqlite_url(state_dir: &Path) -> String {
    format!("sqlite://{}", state_dir.join("console.db").display())
}

pub fn sqlite_path_from_url(url: &str) -> Result<Option<PathBuf>> {
    let rest = url
        .strip_prefix("sqlite://")
        .or_else(|| url.strip_prefix("sqlite:"))
        .context("not a sqlite URL")?;
    let without_query = rest.split('?').next().unwrap_or(rest);
    if without_query == ":memory:" || without_query.is_empty() {
        return Ok(None);
    }
    ensure!(
        !without_query.chars().any(char::is_control),
        "sqlite database path contains control characters"
    );
    Ok(Some(PathBuf::from(without_query)))
}

pub fn format_sqlite_timestamp(dt: DateTime<Utc>) -> String {
    dt.to_rfc3339_opts(SecondsFormat::Millis, true)
}

pub fn parse_sqlite_timestamp(raw: &str) -> Result<DateTime<Utc>, sqlx::Error> {
    if let Ok(dt) = DateTime::parse_from_rfc3339(raw) {
        return Ok(dt.with_timezone(&Utc));
    }
    if let Ok(naive) = chrono::NaiveDateTime::parse_from_str(raw, "%Y-%m-%d %H:%M:%S%.f") {
        return Ok(DateTime::<Utc>::from_naive_utc_and_offset(naive, Utc));
    }
    Err(sqlx::Error::Protocol(format!(
        "invalid sqlite timestamp: {raw}"
    )))
}

#[derive(Clone, Debug)]
pub enum DbPool {
    Postgres(PgPool),
    Sqlite(SqlitePool),
}

#[allow(dead_code)]
impl DbPool {
    pub fn kind(&self) -> DbKind {
        match self {
            Self::Postgres(_) => DbKind::Postgres,
            Self::Sqlite(_) => DbKind::Sqlite,
        }
    }

    pub fn is_sqlite(&self) -> bool {
        matches!(self, Self::Sqlite(_))
    }

    pub fn is_postgres(&self) -> bool {
        matches!(self, Self::Postgres(_))
    }

    #[cfg(test)]
    pub fn pg(&self) -> &PgPool {
        match self {
            Self::Postgres(p) => p,
            Self::Sqlite(_) => panic!("expected postgres pool"),
        }
    }

    pub async fn begin(&self) -> Result<DbTransaction<'static>, sqlx::Error> {
        match self {
            Self::Postgres(pool) => Ok(DbTransaction::Postgres(pool.begin().await?)),
            Self::Sqlite(pool) => Ok(DbTransaction::Sqlite(
                pool.begin_with("BEGIN IMMEDIATE").await?,
            )),
        }
    }

    pub async fn close(&self) {
        match self {
            Self::Postgres(pool) => pool.close().await,
            Self::Sqlite(pool) => pool.close().await,
        }
    }

    pub async fn migrate(&self) -> Result<()> {
        match self {
            Self::Postgres(pool) => {
                sqlx::migrate!("../../migrations").run(pool).await?;
            }
            Self::Sqlite(pool) => {
                sqlx::migrate!("../../migrations_sqlite").run(pool).await?;
            }
        }
        Ok(())
    }
}

pub enum DbTransaction<'a> {
    Postgres(sqlx::Transaction<'a, sqlx::Postgres>),
    Sqlite(sqlx::Transaction<'a, sqlx::Sqlite>),
}

impl<'a> DbTransaction<'a> {
    pub fn is_sqlite(&self) -> bool {
        matches!(self, Self::Sqlite(_))
    }

    pub async fn begin(&mut self) -> Result<DbTransaction<'_>, sqlx::Error> {
        use sqlx::Acquire;
        match self {
            Self::Postgres(tx) => Ok(DbTransaction::Postgres(tx.begin().await?)),
            Self::Sqlite(tx) => Ok(DbTransaction::Sqlite(tx.begin().await?)),
        }
    }

    pub async fn commit(self) -> Result<(), sqlx::Error> {
        match self {
            Self::Postgres(tx) => tx.commit().await,
            Self::Sqlite(tx) => tx.commit().await,
        }
    }

    pub async fn rollback(self) -> Result<(), sqlx::Error> {
        match self {
            Self::Postgres(tx) => tx.rollback().await,
            Self::Sqlite(tx) => tx.rollback().await,
        }
    }
}

pub enum DbExec<'a> {
    PgPool(&'a PgPool),
    PgConn(&'a mut sqlx::PgConnection),
    SqlitePool(&'a SqlitePool),
    SqliteConn(&'a mut sqlx::SqliteConnection),
}

pub trait DbExecutor<'a> {
    fn into_exec(self) -> DbExec<'a>;
}

impl<'a> DbExecutor<'a> for &'a DbPool {
    fn into_exec(self) -> DbExec<'a> {
        match self {
            DbPool::Postgres(p) => DbExec::PgPool(p),
            DbPool::Sqlite(p) => DbExec::SqlitePool(p),
        }
    }
}

impl<'a, 't> DbExecutor<'a> for &'a mut DbTransaction<'t> {
    fn into_exec(self) -> DbExec<'a> {
        match self {
            DbTransaction::Postgres(tx) => DbExec::PgConn(&mut **tx),
            DbTransaction::Sqlite(tx) => DbExec::SqliteConn(&mut **tx),
        }
    }
}

#[derive(Debug)]
pub struct DbQueryResult {
    rows_affected: u64,
}

impl DbQueryResult {
    pub fn rows_affected(&self) -> u64 {
        self.rows_affected
    }
}

pub enum DbRow {
    Postgres(PgRow),
    Sqlite(SqliteRow),
}

impl DbRow {
    pub fn get<'r, T: DbDecode<'r>, I: AsRef<str>>(&'r self, index: I) -> T {
        let name = index.as_ref();
        self.try_get(name)
            .unwrap_or_else(|e| panic!("failed to decode column `{name}`: {e}"))
    }

    pub fn try_get<'r, T: DbDecode<'r>, I: AsRef<str>>(&'r self, index: I) -> Result<T, sqlx::Error> {
        T::decode_col(self, index.as_ref())
    }
}

pub trait DbDecode<'r>: Sized {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error>;
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error>;
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error>;
}

macro_rules! impl_direct_decode {
    ($($ty:ty),* $(,)?) => {
        $(
            impl<'r> DbDecode<'r> for $ty {
                fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
                    match row {
                        DbRow::Postgres(r) => r.try_get(col),
                        DbRow::Sqlite(r) => r.try_get(col),
                    }
                }
                fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
                    row.try_get(0)
                }
                fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
                    row.try_get(0)
                }
            }
            impl<'r> DbDecode<'r> for Option<$ty> {
                fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
                    match row {
                        DbRow::Postgres(r) => r.try_get(col),
                        DbRow::Sqlite(r) => r.try_get(col),
                    }
                }
                fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
                    row.try_get(0)
                }
                fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
                    row.try_get(0)
                }
            }
        )*
    };
}

impl_direct_decode!(String, bool, i16, i32, i64);

impl<'r> DbDecode<'r> for &'r str {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => r.try_get(col),
        }
    }
    fn decode_scalar_pg(_row: PgRow) -> Result<Self, sqlx::Error> {
        Err(sqlx::Error::Protocol(
            "cannot decode borrowed &str as owned scalar".into(),
        ))
    }
    fn decode_scalar_sqlite(_row: SqliteRow) -> Result<Self, sqlx::Error> {
        Err(sqlx::Error::Protocol(
            "cannot decode borrowed &str as owned scalar".into(),
        ))
    }
}

impl<'r> DbDecode<'r> for Option<&'r str> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => r.try_get(col),
        }
    }
    fn decode_scalar_pg(_row: PgRow) -> Result<Self, sqlx::Error> {
        Err(sqlx::Error::Protocol(
            "cannot decode borrowed Option<&str> as owned scalar".into(),
        ))
    }
    fn decode_scalar_sqlite(_row: SqliteRow) -> Result<Self, sqlx::Error> {
        Err(sqlx::Error::Protocol(
            "cannot decode borrowed Option<&str> as owned scalar".into(),
        ))
    }
}

impl<'r> DbDecode<'r> for Uuid {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: String = r.try_get(col)?;
                Uuid::parse_str(&raw)
                    .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid: {e}")))
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: String = row.try_get(0)?;
        Uuid::parse_str(&raw)
            .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid: {e}")))
    }
}

impl<'r> DbDecode<'r> for Option<Uuid> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: Option<String> = r.try_get(col)?;
                raw.map(|s| {
                    Uuid::parse_str(&s)
                        .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid: {e}")))
                })
                .transpose()
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: Option<String> = row.try_get(0)?;
        raw.map(|s| {
            Uuid::parse_str(&s)
                .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid: {e}")))
        })
        .transpose()
    }
}

impl<'r> DbDecode<'r> for Vec<Uuid> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: String = r.try_get(col)?;
                serde_json::from_str(&raw)
                    .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid array: {e}")))
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: String = row.try_get(0)?;
        serde_json::from_str(&raw)
            .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid array: {e}")))
    }
}

impl<'r> DbDecode<'r> for Option<Vec<Uuid>> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: Option<String> = r.try_get(col)?;
                raw.map(|s| {
                    serde_json::from_str(&s).map_err(|e| {
                        sqlx::Error::Protocol(format!("invalid sqlite uuid array: {e}"))
                    })
                })
                .transpose()
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: Option<String> = row.try_get(0)?;
        raw.map(|s| {
            serde_json::from_str(&s)
                .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite uuid array: {e}")))
        })
        .transpose()
    }
}

impl<'r> DbDecode<'r> for Value {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: String = r.try_get(col)?;
                serde_json::from_str(&raw)
                    .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite json: {e}")))
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: String = row.try_get(0)?;
        serde_json::from_str(&raw)
            .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite json: {e}")))
    }
}

impl<'r> DbDecode<'r> for Option<Value> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: Option<String> = r.try_get(col)?;
                raw.map(|s| {
                    serde_json::from_str(&s)
                        .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite json: {e}")))
                })
                .transpose()
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: Option<String> = row.try_get(0)?;
        raw.map(|s| {
            serde_json::from_str(&s)
                .map_err(|e| sqlx::Error::Protocol(format!("invalid sqlite json: {e}")))
        })
        .transpose()
    }
}

impl<'r> DbDecode<'r> for DateTime<Utc> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: String = r.try_get(col)?;
                parse_sqlite_timestamp(&raw)
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: String = row.try_get(0)?;
        parse_sqlite_timestamp(&raw)
    }
}

impl<'r> DbDecode<'r> for Option<DateTime<Utc>> {
    fn decode_col(row: &'r DbRow, col: &str) -> Result<Self, sqlx::Error> {
        match row {
            DbRow::Postgres(r) => r.try_get(col),
            DbRow::Sqlite(r) => {
                let raw: Option<String> = r.try_get(col)?;
                raw.map(|s| parse_sqlite_timestamp(&s)).transpose()
            }
        }
    }
    fn decode_scalar_pg(row: PgRow) -> Result<Self, sqlx::Error> {
        row.try_get(0)
    }
    fn decode_scalar_sqlite(row: SqliteRow) -> Result<Self, sqlx::Error> {
        let raw: Option<String> = row.try_get(0)?;
        raw.map(|s| parse_sqlite_timestamp(&s)).transpose()
    }
}

#[derive(Clone, Debug)]
pub enum DbParam {
    String(Option<String>),
    Uuid(Option<Uuid>),
    UuidArray(Option<Vec<Uuid>>),
    Json(Option<Value>),
    DateTime(Option<DateTime<Utc>>),
    Bool(Option<bool>),
    I16(Option<i16>),
    I32(Option<i32>),
    I64(Option<i64>),
}

impl From<String> for DbParam {
    fn from(v: String) -> Self {
        Self::String(Some(v))
    }
}
impl From<&String> for DbParam {
    fn from(v: &String) -> Self {
        Self::String(Some(v.clone()))
    }
}
impl From<&str> for DbParam {
    fn from(v: &str) -> Self {
        Self::String(Some(v.to_owned()))
    }
}
impl From<Option<String>> for DbParam {
    fn from(v: Option<String>) -> Self {
        Self::String(v)
    }
}
impl From<Option<&String>> for DbParam {
    fn from(v: Option<&String>) -> Self {
        Self::String(v.cloned())
    }
}
impl From<Option<&str>> for DbParam {
    fn from(v: Option<&str>) -> Self {
        Self::String(v.map(ToOwned::to_owned))
    }
}
impl From<&Option<String>> for DbParam {
    fn from(v: &Option<String>) -> Self {
        Self::String(v.clone())
    }
}
impl From<Uuid> for DbParam {
    fn from(v: Uuid) -> Self {
        Self::Uuid(Some(v))
    }
}
impl From<&Uuid> for DbParam {
    fn from(v: &Uuid) -> Self {
        Self::Uuid(Some(*v))
    }
}
impl From<Option<Uuid>> for DbParam {
    fn from(v: Option<Uuid>) -> Self {
        Self::Uuid(v)
    }
}
impl From<&Option<Uuid>> for DbParam {
    fn from(v: &Option<Uuid>) -> Self {
        Self::Uuid(*v)
    }
}
impl From<Vec<Uuid>> for DbParam {
    fn from(v: Vec<Uuid>) -> Self {
        Self::UuidArray(Some(v))
    }
}
impl From<&Vec<Uuid>> for DbParam {
    fn from(v: &Vec<Uuid>) -> Self {
        Self::UuidArray(Some(v.clone()))
    }
}
impl From<&[Uuid]> for DbParam {
    fn from(v: &[Uuid]) -> Self {
        Self::UuidArray(Some(v.to_vec()))
    }
}
impl From<Option<Vec<Uuid>>> for DbParam {
    fn from(v: Option<Vec<Uuid>>) -> Self {
        Self::UuidArray(v)
    }
}
impl From<&Option<Vec<Uuid>>> for DbParam {
    fn from(v: &Option<Vec<Uuid>>) -> Self {
        Self::UuidArray(v.clone())
    }
}
impl From<Value> for DbParam {
    fn from(v: Value) -> Self {
        Self::Json(Some(v))
    }
}
impl From<&Value> for DbParam {
    fn from(v: &Value) -> Self {
        Self::Json(Some(v.clone()))
    }
}
impl From<Option<Value>> for DbParam {
    fn from(v: Option<Value>) -> Self {
        Self::Json(v)
    }
}
impl From<&Option<Value>> for DbParam {
    fn from(v: &Option<Value>) -> Self {
        Self::Json(v.clone())
    }
}
impl From<DateTime<Utc>> for DbParam {
    fn from(v: DateTime<Utc>) -> Self {
        Self::DateTime(Some(v))
    }
}
impl From<&DateTime<Utc>> for DbParam {
    fn from(v: &DateTime<Utc>) -> Self {
        Self::DateTime(Some(*v))
    }
}
impl From<Option<DateTime<Utc>>> for DbParam {
    fn from(v: Option<DateTime<Utc>>) -> Self {
        Self::DateTime(v)
    }
}
impl From<bool> for DbParam {
    fn from(v: bool) -> Self {
        Self::Bool(Some(v))
    }
}
impl From<Option<bool>> for DbParam {
    fn from(v: Option<bool>) -> Self {
        Self::Bool(v)
    }
}
impl From<i16> for DbParam {
    fn from(v: i16) -> Self {
        Self::I16(Some(v))
    }
}
impl From<Option<i16>> for DbParam {
    fn from(v: Option<i16>) -> Self {
        Self::I16(v)
    }
}
impl From<i32> for DbParam {
    fn from(v: i32) -> Self {
        Self::I32(Some(v))
    }
}
impl From<Option<i32>> for DbParam {
    fn from(v: Option<i32>) -> Self {
        Self::I32(v)
    }
}
impl From<i64> for DbParam {
    fn from(v: i64) -> Self {
        Self::I64(Some(v))
    }
}
impl From<Option<i64>> for DbParam {
    fn from(v: Option<i64>) -> Self {
        Self::I64(v)
    }
}

fn bind_pg<'q>(
    mut q: sqlx::query::Query<'q, sqlx::Postgres, sqlx::postgres::PgArguments>,
    params: &'q [DbParam],
) -> sqlx::query::Query<'q, sqlx::Postgres, sqlx::postgres::PgArguments> {
    for p in params {
        q = match p {
            DbParam::String(v) => q.bind(v.as_deref()),
            DbParam::Uuid(v) => q.bind(*v),
            DbParam::UuidArray(v) => q.bind(v.as_deref()),
            DbParam::Json(v) => q.bind(v.as_ref()),
            DbParam::DateTime(v) => q.bind(*v),
            DbParam::Bool(v) => q.bind(*v),
            DbParam::I16(v) => q.bind(*v),
            DbParam::I32(v) => q.bind(*v),
            DbParam::I64(v) => q.bind(*v),
        };
    }
    q
}

fn bind_sqlite<'q>(
    mut q: sqlx::query::Query<'q, sqlx::Sqlite, sqlx::sqlite::SqliteArguments<'q>>,
    params: &'q [DbParam],
) -> sqlx::query::Query<'q, sqlx::Sqlite, sqlx::sqlite::SqliteArguments<'q>> {
    for p in params {
        q = match p {
            DbParam::String(v) => q.bind(v.as_deref()),
            DbParam::Uuid(v) => q.bind(v.map(|u| u.hyphenated().to_string())),
            DbParam::UuidArray(v) => q.bind(v.as_ref().map(|arr| {
                serde_json::to_string(arr).expect("uuid array serializes to json")
            })),
            DbParam::Json(v) => q.bind(v.as_ref().map(|val| {
                serde_json::to_string(val).expect("json value serializes")
            })),
            DbParam::DateTime(v) => q.bind(v.map(format_sqlite_timestamp)),
            DbParam::Bool(v) => q.bind(*v),
            DbParam::I16(v) => q.bind(*v),
            DbParam::I32(v) => q.bind(*v),
            DbParam::I64(v) => q.bind(*v),
        };
    }
    q
}

/// Translates portable PostgreSQL-flavored SQL used in this console into SQLite SQL:
/// - `$N` placeholders -> `?N`
/// - `now()` -> `strftime('%Y-%m-%dT%H:%M:%fZ', 'now')`
/// - `= ANY($N)` -> `IN (SELECT value FROM json_each(?N))`
/// - `FOR UPDATE` -> stripped (SQLite uses `BEGIN IMMEDIATE` write locks)
/// Single-quoted string literals are preserved verbatim.
pub fn translate_sql_for_sqlite(sql: &str) -> Cow<'_, str> {
    let bytes = sql.as_bytes();
    let len = bytes.len();
    let mut out = String::with_capacity(len + 32);
    let mut i = 0;
    let mut in_returning = false;

    while i < len {
        // Preserve single-quoted string literals verbatim (including '' escapes).
        if bytes[i] == b'\'' {
            out.push('\'');
            i += 1;
            while i < len {
                let c = bytes[i] as char;
                out.push(c);
                i += 1;
                if c == '\'' {
                    if i < len && bytes[i] == b'\'' {
                        out.push('\'');
                        i += 1;
                    } else {
                        break;
                    }
                }
            }
            continue;
        }

        // Translate `= ANY($N)` (with optional whitespace) -> `IN (SELECT value FROM json_each(?N))`
        if bytes[i] == b'=' {
            let mut j = i + 1;
            while j < len && bytes[j].is_ascii_whitespace() {
                j += 1;
            }
            if j + 4 <= len && bytes[j..j + 4].eq_ignore_ascii_case(b"ANY(") {
                let mut k = j + 4;
                while k < len && bytes[k].is_ascii_whitespace() {
                    k += 1;
                }
                if k < len && bytes[k] == b'$' {
                    let start = k + 1;
                    let mut end = start;
                    while end < len && bytes[end].is_ascii_digit() {
                        end += 1;
                    }
                    let mut close = end;
                    while close < len && bytes[close].is_ascii_whitespace() {
                        close += 1;
                    }
                    if end > start && close < len && bytes[close] == b')' {
                        if !out.ends_with(char::is_whitespace) {
                            out.push(' ');
                        }
                        out.push_str("IN (SELECT value FROM json_each(?");
                        out.push_str(&sql[start..end]);
                        out.push_str("))");
                        i = close + 1;
                        continue;
                    }
                }
            }
        }

        // Translate `$N` -> `?N`
        if bytes[i] == b'$' && i + 1 < len && bytes[i + 1].is_ascii_digit() {
            out.push('?');
            i += 1;
            while i < len && bytes[i].is_ascii_digit() {
                out.push(bytes[i] as char);
                i += 1;
            }
            continue;
        }

        // In SQLite RETURNING clauses, table-alias prefixes (e.g. `a.tenant_id`)
        // are not accepted; strip `<ident>.` qualifiers after `RETURNING`.
        if in_returning && (bytes[i].is_ascii_alphabetic() || bytes[i] == b'_') {
            let mut j = i + 1;
            while j < len && (bytes[j].is_ascii_alphanumeric() || bytes[j] == b'_') {
                j += 1;
            }
            if j + 1 < len
                && bytes[j] == b'.'
                && (bytes[j + 1].is_ascii_alphabetic() || bytes[j + 1] == b'_')
            {
                i = j + 1;
                continue;
            }
        }

        // Word-boundary keywords: `now()`, `FOR UPDATE`, `FOR SHARE`, `IS [NOT] DISTINCT FROM`, `RETURNING`
        let is_word_start = i == 0 || !(bytes[i - 1].is_ascii_alphanumeric() || bytes[i - 1] == b'_');
        if is_word_start {
            if i + 9 <= len
                && bytes[i..i + 9].eq_ignore_ascii_case(b"RETURNING")
                && (i + 9 == len
                    || !(bytes[i + 9].is_ascii_alphanumeric() || bytes[i + 9] == b'_'))
            {
                in_returning = true;
                out.push_str(&sql[i..i + 9]);
                i += 9;
                continue;
            }
            if i + 5 <= len && bytes[i..i + 5].eq_ignore_ascii_case(b"now()") {
                out.push_str("strftime('%Y-%m-%dT%H:%M:%fZ', 'now')");
                i += 5;
                continue;
            }
            if i + 22 <= len
                && bytes[i..i + 22].eq_ignore_ascii_case(b"FOR UPDATE SKIP LOCKED")
                && (i + 22 == len
                    || !(bytes[i + 22].is_ascii_alphanumeric() || bytes[i + 22] == b'_'))
            {
                i += 22;
                continue;
            }
            if i + 10 <= len
                && bytes[i..i + 10].eq_ignore_ascii_case(b"FOR UPDATE")
                && (i + 10 == len
                    || !(bytes[i + 10].is_ascii_alphanumeric() || bytes[i + 10] == b'_'))
            {
                i += 10;
                continue;
            }
            if i + 20 <= len
                && bytes[i..i + 20].eq_ignore_ascii_case(b"IS NOT DISTINCT FROM")
                && (i + 20 == len
                    || !(bytes[i + 20].is_ascii_alphanumeric() || bytes[i + 20] == b'_'))
            {
                out.push_str("IS");
                i += 20;
                continue;
            }
            if i + 16 <= len
                && bytes[i..i + 16].eq_ignore_ascii_case(b"IS DISTINCT FROM")
                && (i + 16 == len
                    || !(bytes[i + 16].is_ascii_alphanumeric() || bytes[i + 16] == b'_'))
            {
                out.push_str("IS NOT");
                i += 16;
                continue;
            }
            if i + 9 <= len
                && bytes[i..i + 9].eq_ignore_ascii_case(b"FOR SHARE")
                && (i + 9 == len
                    || !(bytes[i + 9].is_ascii_alphanumeric() || bytes[i + 9] == b'_'))
            {
                i += 9;
                // Optionally strip `OF a, b` table list following `FOR SHARE`
                let mut j = i;
                while j < len && bytes[j].is_ascii_whitespace() {
                    j += 1;
                }
                if j + 2 <= len
                    && bytes[j..j + 2].eq_ignore_ascii_case(b"OF")
                    && (j + 2 == len || bytes[j + 2].is_ascii_whitespace())
                {
                    j += 2;
                    while j < len {
                        while j < len && bytes[j].is_ascii_whitespace() {
                            j += 1;
                        }
                        while j < len && (bytes[j].is_ascii_alphanumeric() || bytes[j] == b'_') {
                            j += 1;
                        }
                        while j < len && bytes[j].is_ascii_whitespace() {
                            j += 1;
                        }
                        if j < len && bytes[j] == b',' {
                            j += 1;
                            continue;
                        }
                        break;
                    }
                    i = j;
                }
                continue;
            }
        }

        let ch = sql[i..].chars().next().unwrap();
        out.push(ch);
        i += ch.len_utf8();
    }

    Cow::Owned(out)
}

pub struct DbQuery<'q> {
    sql: &'q str,
    params: Vec<DbParam>,
}

pub fn query(sql: &str) -> DbQuery<'_> {
    DbQuery {
        sql,
        params: Vec::new(),
    }
}

impl<'q> DbQuery<'q> {
    pub fn bind<T: Into<DbParam>>(mut self, value: T) -> Self {
        self.params.push(value.into());
        self
    }

    pub async fn execute<'e>(self, exec: impl DbExecutor<'e>) -> Result<DbQueryResult, sqlx::Error> {
        match exec.into_exec() {
            DbExec::PgPool(pool) => {
                let res = bind_pg(sqlx::query(self.sql), &self.params)
                    .execute(pool)
                    .await?;
                Ok(DbQueryResult {
                    rows_affected: res.rows_affected(),
                })
            }
            DbExec::PgConn(conn) => {
                let res = bind_pg(sqlx::query(self.sql), &self.params)
                    .execute(conn)
                    .await?;
                Ok(DbQueryResult {
                    rows_affected: res.rows_affected(),
                })
            }
            DbExec::SqlitePool(pool) => {
                let translated = translate_sql_for_sqlite(self.sql);
                let res = bind_sqlite(sqlx::query(&translated), &self.params)
                    .execute(pool)
                    .await?;
                Ok(DbQueryResult {
                    rows_affected: res.rows_affected(),
                })
            }
            DbExec::SqliteConn(conn) => {
                let translated = translate_sql_for_sqlite(self.sql);
                let res = bind_sqlite(sqlx::query(&translated), &self.params)
                    .execute(conn)
                    .await?;
                Ok(DbQueryResult {
                    rows_affected: res.rows_affected(),
                })
            }
        }
    }

    pub async fn fetch_one<'e>(self, exec: impl DbExecutor<'e>) -> Result<DbRow, sqlx::Error> {
        match exec.into_exec() {
            DbExec::PgPool(pool) => Ok(DbRow::Postgres(
                bind_pg(sqlx::query(self.sql), &self.params)
                    .fetch_one(pool)
                    .await?,
            )),
            DbExec::PgConn(conn) => Ok(DbRow::Postgres(
                bind_pg(sqlx::query(self.sql), &self.params)
                    .fetch_one(conn)
                    .await?,
            )),
            DbExec::SqlitePool(pool) => {
                let translated = translate_sql_for_sqlite(self.sql);
                Ok(DbRow::Sqlite(
                    bind_sqlite(sqlx::query(&translated), &self.params)
                        .fetch_one(pool)
                        .await?,
                ))
            }
            DbExec::SqliteConn(conn) => {
                let translated = translate_sql_for_sqlite(self.sql);
                Ok(DbRow::Sqlite(
                    bind_sqlite(sqlx::query(&translated), &self.params)
                        .fetch_one(conn)
                        .await?,
                ))
            }
        }
    }

    pub async fn fetch_optional<'e>(
        self,
        exec: impl DbExecutor<'e>,
    ) -> Result<Option<DbRow>, sqlx::Error> {
        match exec.into_exec() {
            DbExec::PgPool(pool) => Ok(bind_pg(sqlx::query(self.sql), &self.params)
                .fetch_optional(pool)
                .await?
                .map(DbRow::Postgres)),
            DbExec::PgConn(conn) => Ok(bind_pg(sqlx::query(self.sql), &self.params)
                .fetch_optional(conn)
                .await?
                .map(DbRow::Postgres)),
            DbExec::SqlitePool(pool) => {
                let translated = translate_sql_for_sqlite(self.sql);
                Ok(bind_sqlite(sqlx::query(&translated), &self.params)
                    .fetch_optional(pool)
                    .await?
                    .map(DbRow::Sqlite))
            }
            DbExec::SqliteConn(conn) => {
                let translated = translate_sql_for_sqlite(self.sql);
                Ok(bind_sqlite(sqlx::query(&translated), &self.params)
                    .fetch_optional(conn)
                    .await?
                    .map(DbRow::Sqlite))
            }
        }
    }

    pub async fn fetch_all<'e>(
        self,
        exec: impl DbExecutor<'e>,
    ) -> Result<Vec<DbRow>, sqlx::Error> {
        match exec.into_exec() {
            DbExec::PgPool(pool) => Ok(bind_pg(sqlx::query(self.sql), &self.params)
                .fetch_all(pool)
                .await?
                .into_iter()
                .map(DbRow::Postgres)
                .collect()),
            DbExec::PgConn(conn) => Ok(bind_pg(sqlx::query(self.sql), &self.params)
                .fetch_all(conn)
                .await?
                .into_iter()
                .map(DbRow::Postgres)
                .collect()),
            DbExec::SqlitePool(pool) => {
                let translated = translate_sql_for_sqlite(self.sql);
                Ok(bind_sqlite(sqlx::query(&translated), &self.params)
                    .fetch_all(pool)
                    .await?
                    .into_iter()
                    .map(DbRow::Sqlite)
                    .collect())
            }
            DbExec::SqliteConn(conn) => {
                let translated = translate_sql_for_sqlite(self.sql);
                Ok(bind_sqlite(sqlx::query(&translated), &self.params)
                    .fetch_all(conn)
                    .await?
                    .into_iter()
                    .map(DbRow::Sqlite)
                    .collect())
            }
        }
    }
}

pub struct DbQueryScalar<'q, T> {
    sql: &'q str,
    params: Vec<DbParam>,
    _marker: std::marker::PhantomData<T>,
}

pub fn query_scalar<T>(sql: &str) -> DbQueryScalar<'_, T> {
    DbQueryScalar {
        sql,
        params: Vec::new(),
        _marker: std::marker::PhantomData,
    }
}

impl<'q, T> DbQueryScalar<'q, T>
where
    T: for<'r> DbDecode<'r>,
{
    pub fn bind<P: Into<DbParam>>(mut self, value: P) -> Self {
        self.params.push(value.into());
        self
    }

    pub async fn fetch_one<'e>(self, exec: impl DbExecutor<'e>) -> Result<T, sqlx::Error> {
        let row = DbQuery {
            sql: self.sql,
            params: self.params,
        }
        .fetch_one(exec)
        .await?;
        match row {
            DbRow::Postgres(r) => T::decode_scalar_pg(r),
            DbRow::Sqlite(r) => T::decode_scalar_sqlite(r),
        }
    }

    pub async fn fetch_optional<'e>(
        self,
        exec: impl DbExecutor<'e>,
    ) -> Result<Option<T>, sqlx::Error> {
        let row = DbQuery {
            sql: self.sql,
            params: self.params,
        }
        .fetch_optional(exec)
        .await?;
        match row {
            None => Ok(None),
            Some(DbRow::Postgres(r)) => Ok(Some(T::decode_scalar_pg(r)?)),
            Some(DbRow::Sqlite(r)) => Ok(Some(T::decode_scalar_sqlite(r)?)),
        }
    }

    pub async fn fetch_all<'e>(self, exec: impl DbExecutor<'e>) -> Result<Vec<T>, sqlx::Error> {
        let rows = DbQuery {
            sql: self.sql,
            params: self.params,
        }
        .fetch_all(exec)
        .await?;
        rows.into_iter()
            .map(|row| match row {
                DbRow::Postgres(r) => T::decode_scalar_pg(r),
                DbRow::Sqlite(r) => T::decode_scalar_sqlite(r),
            })
            .collect()
    }
}

pub async fn connect_pool(url: &str, max_connections: u32, create_if_missing: bool) -> Result<DbPool> {
    match DbKind::from_url(url)? {
        DbKind::Postgres => {
            let pool = PgPoolOptions::new()
                .max_connections(max_connections)
                .acquire_timeout(Duration::from_secs(5))
                .connect(url)
                .await?;
            Ok(DbPool::Postgres(pool))
        }
        DbKind::Sqlite => {
            let maybe_path = sqlite_path_from_url(url)?;
            let is_memory = maybe_path.is_none();
            if let Some(path) = &maybe_path {
                if let Some(parent) = path.parent().filter(|p| !p.as_os_str().is_empty()) {
                    if create_if_missing {
                        std::fs::create_dir_all(parent)?;
                    }
                }
            }
            let opts = SqliteConnectOptions::from_str(url)?
                .create_if_missing(create_if_missing)
                .journal_mode(if is_memory {
                    SqliteJournalMode::Memory
                } else {
                    SqliteJournalMode::Wal
                })
                .synchronous(SqliteSynchronous::Full)
                .foreign_keys(true)
                .busy_timeout(Duration::from_secs(10));
            let pool = SqlitePoolOptions::new()
                .max_connections(if is_memory { 1 } else { max_connections })
                .acquire_timeout(Duration::from_secs(5))
                .connect_with(opts)
                .await?;
            if let Some(path) = &maybe_path {
                #[cfg(unix)]
                if path.exists() {
                    use std::os::unix::fs::PermissionsExt;
                    let _ = std::fs::set_permissions(path, std::fs::Permissions::from_mode(0o600));
                }
            }
            Ok(DbPool::Sqlite(pool))
        }
    }
}

pub async fn connect(url: &str) -> Result<DbPool> {
    let pool = connect_pool(url, 12, true).await?;
    pool.migrate().await?;
    Ok(pool)
}

pub async fn event<'e>(
    pool: impl DbExecutor<'e>,
    tenant: &str,
    kind: &str,
    target: &str,
    revision: i64,
    data: Value,
) -> Result<()> {
    query("INSERT INTO mgmt_events(tenant_id,kind,target,revision,data) VALUES($1,$2,$3,$4,$5)")
        .bind(tenant)
        .bind(kind)
        .bind(target)
        .bind(revision)
        .bind(data)
        .execute(pool)
        .await?;
    Ok(())
}

pub async fn audit<'e>(
    pool: impl DbExecutor<'e>,
    tenant: &str,
    actor: &str,
    operation: &str,
    target: &str,
    outcome: &str,
) -> Result<()> {
    query("INSERT INTO mgmt_audit(tenant_id,actor,operation,target,outcome) VALUES($1,$2,$3,$4,$5)")
        .bind(tenant)
        .bind(actor)
        .bind(operation)
        .bind(target)
        .bind(outcome)
        .execute(pool)
        .await?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sqlite_sql_translation_preserves_literals_and_rewrites_constructs() {
        let sql = "SELECT id FROM t WHERE id = ANY($1) AND created_at <= now() AND note = 'now() $2 FOR UPDATE' FOR UPDATE";
        let got = translate_sql_for_sqlite(sql);
        assert_eq!(
            got,
            "SELECT id FROM t WHERE id IN (SELECT value FROM json_each(?1)) AND created_at <= strftime('%Y-%m-%dT%H:%M:%fZ', 'now') AND note = 'now() $2 FOR UPDATE' "
        );
    }

    #[tokio::test]
    async fn sqlite_migrations_and_roundtrips_succeed() {
        let pool = connect("sqlite::memory:").await.unwrap();
        assert!(pool.is_sqlite());

        let uid = Uuid::new_v4();
        let now = Utc::now();
        query("INSERT INTO mgmt_users(id,tenant_id,username,password_hash,role) VALUES($1,$2,$3,$4,'admin')")
            .bind(uid)
            .bind("t1")
            .bind("alice")
            .bind("hash")
            .execute(&pool)
            .await
            .unwrap();

        let count: i64 = query_scalar("SELECT count(*) FROM mgmt_users WHERE id = ANY($1)")
            .bind(vec![uid])
            .fetch_one(&pool)
            .await
            .unwrap();
        assert_eq!(count, 1);

        query("INSERT INTO mgmt_gateways(id,tenant_id,name,certificate_sha256,capabilities,last_seen) VALUES($1,$2,$3,$4,$5,$6)")
            .bind("gw-1")
            .bind("t1")
            .bind("GW 1")
            .bind("a".repeat(64))
            .bind(serde_json::json!(["kura.catalog.read.v1"]))
            .bind(now)
            .execute(&pool)
            .await
            .unwrap();

        let row = query("SELECT capabilities, last_seen, enabled FROM mgmt_gateways WHERE id=$1")
            .bind("gw-1")
            .fetch_one(&pool)
            .await
            .unwrap();
        assert_eq!(
            row.get::<Value, _>("capabilities"),
            serde_json::json!(["kura.catalog.read.v1"])
        );
        let read_ts: DateTime<Utc> = row.get("last_seen");
        assert!((read_ts - now).num_milliseconds().abs() <= 1);
        assert!(row.get::<bool, _>("enabled"));

        // Verify UPDATE ... AS alias ... FROM ... RETURNING alias.col works in bundled SQLite
        let mut tx = pool.begin().await.unwrap();
        let updated = query(
            "UPDATE mgmt_gateways AS g SET name=$2 FROM mgmt_users u WHERE g.id=$1 AND u.id=$3 AND u.tenant_id=g.tenant_id RETURNING g.name",
        )
        .bind("gw-1")
        .bind("GW 1 Renamed")
        .bind(uid)
        .fetch_one(&mut tx)
        .await
        .unwrap();
        assert_eq!(updated.get::<String, _>("name"), "GW 1 Renamed");
        tx.commit().await.unwrap();
    }

    #[tokio::test]
    async fn sqlite_file_backed_full_console_subsystem_workflow() {
        use std::os::unix::fs::PermissionsExt;

        let dir = tempfile::tempdir().unwrap();
        std::fs::set_permissions(dir.path(), std::fs::Permissions::from_mode(0o700)).unwrap();
        let db_url = default_sqlite_url(dir.path());
        let db_path = dir.path().join("console.db");

        let pool = connect(&db_url).await.unwrap();
        assert!(pool.is_sqlite());
        assert!(db_path.is_file());
        assert_eq!(
            std::fs::metadata(&db_path).unwrap().permissions().mode() & 0o777,
            0o600
        );

        // 1. Bootstrap admin + second admin
        crate::auth::ensure_bootstrap_admin(&pool).await.unwrap();
        crate::auth::ensure_bootstrap_admin(&pool).await.unwrap(); // idempotent
        let admin1: Uuid = query_scalar("SELECT id FROM mgmt_users WHERE username='admin'")
            .fetch_one(&pool)
            .await
            .unwrap();
        query("UPDATE mgmt_users SET must_change_password=false, tenant_id='t1' WHERE id=$1")
            .bind(admin1)
            .execute(&pool)
            .await
            .unwrap();
        let admin2 = Uuid::new_v4();
        query("INSERT INTO mgmt_users(id,tenant_id,username,password_hash,role,must_change_password) VALUES($1,'t1','admin2','unused','admin',false)")
            .bind(admin2)
            .execute(&pool)
            .await
            .unwrap();

        // 2. Task cipher prepare_storage + rotate_storage
        let key1_path = dir.path().join("task1.key");
        let key2_path = dir.path().join("task2.key");
        crate::task_crypto::create_key(&key1_path).unwrap();
        crate::task_crypto::create_key(&key2_path).unwrap();
        let cipher1 = crate::task_crypto::TaskCipher::load(&key1_path).unwrap();
        let cipher2 = crate::task_crypto::TaskCipher::load(&key2_path).unwrap();
        assert_eq!(cipher1.prepare_storage(&pool).await.unwrap(), 0);
        assert!(cipher1.matches_storage(&pool).await.unwrap());

        // 3. Gateway registration + duplicate rejection
        let fp1 = "1".repeat(64);
        let fp2 = "2".repeat(64);
        crate::gateway_registration::register(&pool, "gw-sqlite-1", "t1", "SQLite GW 1", &fp1, "admin")
            .await
            .unwrap();
        assert!(
            crate::gateway_registration::register(&pool, "gw-sqlite-1", "t1", "Dup", &fp2, "admin")
                .await
                .is_err()
        );

        // 4. Transfer approval workflow (decide_approval with UPDATE ... FROM ... RETURNING)
        let approval_id = Uuid::new_v4();
        query("INSERT INTO mgmt_transfer_approvals(id,tenant_id,gateway_id,expected_generation,to_generation,new_gateway_id,new_endpoint,new_client_ca_sha256,new_client_certificate_sha256,requested_by) VALUES($1,'t1','gw-sqlite-1',1,2,'gw-sqlite-1','https://other.invalid','ca','cert',$2)")
            .bind(approval_id)
            .bind(admin1)
            .execute(&pool)
            .await
            .unwrap();
        // Same admin cannot self-approve
        assert!(
            crate::transfer::decide_approval(
                &pool,
                Some("t1"),
                approval_id,
                admin1,
                crate::transfer::ApprovalAction::Approve
            )
            .await
            .unwrap()
            .is_none()
        );
        // Second admin approves
        assert_eq!(
            crate::transfer::decide_approval(
                &pool,
                Some("t1"),
                approval_id,
                admin2,
                crate::transfer::ApprovalAction::Approve
            )
            .await
            .unwrap(),
            Some("gw-sqlite-1".into())
        );

        // 5. Gateway certificate rotation (reserve -> begin_application -> publish -> read)
        let rot_op = Uuid::new_v4();
        let rot_req = crate::gateway_certificate::Request {
            operation: rot_op,
            gateway: "gw-sqlite-1".into(),
            tenant: "t1".into(),
            previous: fp1.clone(),
            previous_generation: Some(1),
            certificate: Some(fp2.clone()),
            pem_hash: "3".repeat(64),
            bundle: false,
        };
        assert!(
            crate::gateway_certificate::reserve(&pool, &rot_req, "admin", None)
                .await
                .map_err(|e| e.code())
                .unwrap()
        );
        let mut tx = pool.begin().await.unwrap();
        cipher1.lock_storage(&mut tx).await.unwrap();
        assert!(
            crate::gateway_certificate::begin_application(&mut tx, &rot_req)
                .await
                .map_err(|e| e.code())
                .unwrap()
        );
        crate::gateway_certificate::publish(&mut tx, &rot_req, "admin")
            .await
            .map_err(|e| e.code())
            .unwrap();
        tx.commit().await.unwrap();
        let receipt = crate::gateway_certificate::read(&pool, "t1", "gw-sqlite-1", rot_op)
            .await
            .map_err(|e| e.code())
            .unwrap();
        assert_eq!(receipt["state"], "APPLIED");
        assert_eq!(receipt["bindingGeneration"], 2);

        // 6. Task encryption + lifecycle (on_connect, expire_tasks, reconciliation_batch) + key rotation
        let task_id = Uuid::new_v4();
        let ctx = crate::task_crypto::TaskContext {
            id: task_id,
            tenant: "t1".into(),
            gateway: "gw-sqlite-1".into(),
            operation: 49,
        };
        let sealed = cipher1
            .seal(&ctx, "input", &serde_json::json!({"kuraCatalogRead": {"method": "kura.inventory.summary"}}))
            .unwrap();
        let epoch = Uuid::new_v4();
        query("UPDATE mgmt_gateways SET connection_epoch=$2, online_reported=true, last_seen=now() WHERE id=$1")
            .bind("gw-sqlite-1")
            .bind(epoch)
            .execute(&pool)
            .await
            .unwrap();
        query("INSERT INTO mgmt_tasks(id,gateway_id,tenant_id,actor_id,operation,idempotency_key,state,binding_generation,expires_at,input) VALUES($1,'gw-sqlite-1','t1',$2,49,'k1','QUEUED',2,$3,$4)")
            .bind(task_id)
            .bind(admin1)
            .bind(Utc::now() + chrono::Duration::minutes(5))
            .bind(sealed)
            .execute(&pool)
            .await
            .unwrap();
        let mut tx = pool.begin().await.unwrap();
        crate::task_lifecycle::on_connect(&mut tx, "gw-sqlite-1", 2)
            .await
            .unwrap();
        crate::task_lifecycle::expire_tasks(&mut tx).await.unwrap();
        tx.commit().await.unwrap();
        assert_eq!(cipher1.rotate_storage(&cipher2, &pool).await.unwrap(), 1);
        assert!(cipher2.matches_storage(&pool).await.unwrap());

        // 7. CA custody policy (propose + 2-admin approve using uuid[] JSON + ANY($N))
        let principal1 = crate::auth::Principal {
            id: admin1,
            tenant_id: "t1".into(),
            username: "admin".into(),
            role: "admin".into(),
            csrf: "c1".into(),
            must_change_password: false,
        };
        let principal2 = crate::auth::Principal {
            id: admin2,
            tenant_id: "t1".into(),
            username: "admin2".into(),
            role: "admin".into(),
            csrf: "c2".into(),
            must_change_password: false,
        };
        let pol_op = Uuid::new_v4();
        let mut roster = vec![admin1, admin2];
        roster.sort_unstable();
        let mut change: crate::ca_policy::Change = serde_json::from_value(serde_json::json!({
            "operationId": pol_op,
            "expectedRevision": 0,
            "requiredCount": 2,
            "custodianIds": roster,
        }))
        .unwrap();
        assert!(change.normalize());
        assert!(crate::ca_policy::propose(&pool, &principal1, change).await.unwrap().is_some());
        assert!(crate::ca_policy::approve(&pool, &principal1, pol_op).await.unwrap().is_some());
        let final_pol = crate::ca_policy::approve(&pool, &principal2, pol_op)
            .await
            .unwrap()
            .unwrap();
        let pol_json = serde_json::to_value(&final_pol).unwrap();
        assert_eq!(pol_json["appliedRevision"], 1);

        // 8. Reopen persistence check + VACUUM INTO backup snapshot
        let snap_path = dir.path().join("snapshot.db");
        match &pool {
            DbPool::Sqlite(sq) => {
                sqlx::query("VACUUM INTO ?1")
                    .bind(snap_path.to_string_lossy().as_ref())
                    .execute(sq)
                    .await
                    .unwrap();
            }
            _ => unreachable!(),
        }
        pool.close().await;

        let reopened = connect(&format!("sqlite://{}", snap_path.display()))
            .await
            .unwrap();
        assert!(cipher2.matches_storage(&reopened).await.unwrap());
        let gw_count: i64 = query_scalar("SELECT count(*) FROM mgmt_gateways")
            .fetch_one(&reopened)
            .await
            .unwrap();
        assert_eq!(gw_count, 1);
        reopened.close().await;
    }
}
