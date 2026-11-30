//! Words the library's parts show on their own (buttons, titles). English by default; an app in another language
//! sets them once at start: `text::set(&text::FR)`. Same table as the Solid `text.ts` (the words the Rust parts use).

use std::sync::RwLock;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct QuagText {
    pub cancel: &'static str,
    pub retry: &'static str,
    pub roll_back: &'static str,
    pub close: &'static str,
    pub search_placeholder: &'static str,
    pub commands: &'static str,
    pub keys: &'static str,
}

pub const EN: QuagText = QuagText {
    cancel: "Cancel", retry: "Retry", roll_back: "Roll back", close: "Close", search_placeholder: "Search…",
    commands: "Commands", keys: "Keys",
};

/// French, ready to use: `text::set(&text::FR)`.
pub const FR: QuagText = QuagText {
    cancel: "Annuler", retry: "Réessayer", roll_back: "Revenir en arrière", close: "Fermer", search_placeholder: "Rechercher…",
    commands: "Commandes", keys: "Touches",
};

static CURRENT: RwLock<&'static QuagText> = RwLock::new(&EN);

/// Replaces the library's words (call before the first draw).
pub fn set(t: &'static QuagText) { *CURRENT.write().unwrap_or_else(|e| e.into_inner()) = t; }

/// The library's words as set now.
pub fn qt() -> &'static QuagText { *CURRENT.read().unwrap_or_else(|e| e.into_inner()) }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn english_by_default_and_french_ready() {
        // (Switching is left out here: tests run side by side and draw these words.)
        assert_eq!(qt(), &EN);
        assert_eq!(FR.cancel, "Annuler");
        assert_ne!(FR, EN);
    }
}
