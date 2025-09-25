use anyhow::Result;
use std::time::Duration;

use crate::scanner::{Scannable, Scanner};
use escl::discover;

pub struct Escl {}

impl Scannable for Escl {
    fn get_scanners(&self) -> Result<Vec<Scanner>> {
        let rt = tokio::runtime::Handle::current();

        let scanners: Vec<escl::Scanner> = rt
            .block_on(discover(Duration::from_secs(5)))?
            .iter()
            .map(escl::Scanner::from)
            .collect();

        println!("{:?}", scanners);

        Ok(vec![])
    }
    fn acquire_images(&self, scanner: &Scanner) -> Result<Vec<Vec<u8>>> {
        todo!();
    }
}

impl Escl {
    pub fn new() -> Result<Escl> {
        Ok(Escl {})
    }
}
