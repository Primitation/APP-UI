//! Number formatting shared by all parts, so units read the same everywhere (DESIGN.md "Numbers, units").
//! The rules live in the shared core (libquag), so every stack prints the same text.

use crate::core;

/// Bytes in binary units: `512 B`, `8.5 KiB`, `412 MiB`, `1.4 GiB`.
pub fn bytes(b: u64) -> String { core::bytes(b) }

/// `used / limit` with one unit: `412 / 512 MiB` (the unit of the limit).
pub fn bytes_of(used: u64, limit: u64) -> String { core::bytes_of(used, limit) }

/// How long ago: `now`, `12s ago`, `3m ago`, `2h ago`, `4d ago`.
pub fn age(secs: u64) -> String { core::age(secs) }

/// How long something has run: `45s`, `12m`, `3h 20m`, `2d 4h`.
pub fn uptime(secs: u64) -> String { core::uptime(secs) }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn units() {
        assert_eq!(bytes(512), "512 B");
        assert_eq!(bytes(412 * 1024 * 1024), "412 MiB");
        assert_eq!(bytes(1_503_238_553), "1.4 GiB");
        assert_eq!(bytes(1024 * 1024 * 1024), "1 GiB");
        assert_eq!(bytes_of(412 * 1024 * 1024, 512 * 1024 * 1024), "412 / 512 MiB");
        assert_eq!(bytes_of(900 * 1024 * 1024, 2 * 1024 * 1024 * 1024), "0.9 / 2 GiB");
        assert_eq!(age(3), "now");
        assert_eq!(age(190), "3m ago");
        assert_eq!(uptime(12_000), "3h 20m");
        assert_eq!(uptime(187_200), "2d 4h");
    }
}
