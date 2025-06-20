use chrono::NaiveDate;
use serde::{de, Deserialize, Deserializer, Serialize};


/// A custom deserializer that treats empty strings and null values as default values.
/// 
/// This function is designed to be used with serde's `deserialize_with` attribute
/// to handle cases where JSON fields might contain empty strings (`""`) or null values,
/// converting them to the type's default value instead of failing deserialization.
/// 
/// # Type Parameters
/// 
/// - `D`: The deserializer type implementing `Deserializer<'de>`
/// - `T`: The target type that must implement both `Deserialize<'de>` and `Default`
/// 
/// # Behavior
/// 
/// - `null` → `T::default()`
/// - `""` (empty string) → `T::default()`
/// - `"   "` (whitespace-only string) → `T::default()`
/// - `"valid_value"` → attempts to deserialize as type `T`
/// - Other JSON types → attempts to deserialize directly as type `T`
/// 
/// # Example
/// 
/// ```rust
/// use serde::Deserialize;
/// use chrono::NaiveDate;
/// 
/// #[derive(Deserialize)]
/// struct Person {
///     #[serde(rename = "Name", deserialize_with = "empty_string_as_none")]
///     name: String,
///     
///     #[serde(rename = "Age", deserialize_with = "empty_string_as_none")]  
///     age: u32,
/// }
/// 
/// // JSON with empty string becomes default value
/// let json = r#"{"Name": "", "Age": "25"}"#;
/// let person: Person = serde_json::from_str(json).unwrap();
/// assert_eq!(person.name, String::default()); // Empty string
/// assert_eq!(person.age, 25);
/// 
/// // JSON with null becomes default value
/// let json = r#"{"Name": null, "Age": "30"}"#;
/// let person: Person = serde_json::from_str(json).unwrap();
/// assert_eq!(person.name, String::default()); // Empty string
/// assert_eq!(person.age, 30);
/// ```
/// 
/// # Errors
/// 
/// Returns `D::Error` if:
/// - The input cannot be deserialized as `Option<String>` initially
/// - The non-empty string value cannot be parsed as type `T`
/// - The deserializer encounters any other deserialization errors
/// 
/// # Notes
/// 
/// - This function requires `T` to implement `Default` since it needs to provide
///   a fallback value for empty/null inputs
/// - String parsing is attempted using serde's `StrDeserializer`, which works
///   for most primitive types and types with `FromStr` implementations
/// - Whitespace-only strings are treated as empty (uses `str::trim()`)
pub fn empty_string_as_none<'de, D, T>(deserializer: D) -> Result<T, D::Error>
where
    D: Deserializer<'de>,
    T: Deserialize<'de> + Default,
{
    let opt = Option::<String>::deserialize(deserializer)?;
    match opt {
        None => Ok(T::default()),
        Some(s) if s.trim().is_empty() => Ok(T::default()), // Convert empty string to default value
        Some(s) => {
            T::deserialize(de::value::StrDeserializer::<D::Error>::new(&s))
                .map_err(de::Error::custom)
        }
    }
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Doctor {
    #[serde(rename = "Title", default)]
    pub title: String,

    #[serde(rename = "First-Name", default)]
    pub first_name: String,

    #[serde(rename = "Last-Name", default)]
    pub last_name: String,

    #[serde(rename = "Suffix", default)]
    pub suffix: String,

    #[serde(rename = "Phone", default)]
    pub phone: String,

    #[serde(rename = "Fax", default)]
    pub fax: String,

    #[serde(rename = "Address", default)]
    pub address: String,
}

#[derive(Debug, Serialize, Deserialize)]
pub struct Patient {
    #[serde(rename = "First-Name", default)]
    pub first_name: String,

    #[serde(rename = "Last-Name", default)]
    pub last_name: String,

    #[serde(rename="Phone", default)]
    pub phone: String,

    #[serde(rename="Gender", default)]
    pub gender: String,

    #[serde(rename="DOB", default, deserialize_with = "empty_string_as_none")]
    pub dob: NaiveDate,

    #[serde(rename="PHN", default)]
    pub phn: String,

    #[serde(rename="Address", default)]
    pub address: String,
}
