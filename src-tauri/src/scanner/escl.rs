use anyhow::Result;
use std::time::Duration;

use crate::scanner::{ScannableAsync, Scanner};
use escl::discover;

pub struct Escl {}

impl ScannableAsync for Escl {
    async fn get_scanners(&self) -> Result<Vec<Scanner>> {
        let scanners: Vec<escl::Scanner> = discover(Duration::from_secs(5))
            .await?
            .iter()
            .map(escl::Scanner::from)
            .collect();

        println!("{:?}", scanners);

        Ok(vec![])
    }
    async fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>> {
        todo!();
    }
}

impl Escl {
    pub fn new() -> Result<Escl> {
        Ok(Escl {})
    }
}
