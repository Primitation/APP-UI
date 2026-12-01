/**
 * Words the library's parts show on their own (buttons, labels, the help). English by default; an app in another
 * language sets them once at start: `setQuagText({ cancel: "Annuler", … })`. Same table as the Rust `text` module.
 */
export interface QuagText {
  loading: string; secret: string; show: string; hide: string; copy: string; copied: string;
  cancel: string; retry: string; rollBack: string; close: string; decrease: string; increase: string;
  search: string; searchPlaceholder: string; filterPlaceholder: string; resize: string; breadcrumbs: string;
  commands: string; commandPlaceholder: string; keyboardShortcuts: string; keys: string; menu: string;
  /** Built-in keys of every page (the help and the palette). */
  appGroup: string; keyCommands: string; keyHelp: string; keyHelpCommand: string; keyBack: string; keyEsc: string;
}

const EN: QuagText = {
  loading: "Loading", secret: "Secret", show: "Show", hide: "Hide", copy: "Copy", copied: "Copied",
  cancel: "Cancel", retry: "Retry", rollBack: "Roll back", close: "Close", decrease: "Decrease", increase: "Increase",
  search: "Search", searchPlaceholder: "Search…", filterPlaceholder: "Filter…", resize: "Resize", breadcrumbs: "Breadcrumbs",
  commands: "Commands", commandPlaceholder: "Type a command…", keyboardShortcuts: "Keyboard shortcuts", keys: "Keys", menu: "Menu",
  appGroup: "App", keyCommands: "commands", keyHelp: "this help", keyHelpCommand: "Show keys", keyBack: "close / back", keyEsc: "Esc",
};

/** French, ready to use: `setQuagText(QUAG_TEXT_FR)`. */
export const QUAG_TEXT_FR: QuagText = {
  loading: "Chargement", secret: "Secret", show: "Afficher", hide: "Masquer", copy: "Copier", copied: "Copié",
  cancel: "Annuler", retry: "Réessayer", rollBack: "Revenir en arrière", close: "Fermer", decrease: "Diminuer", increase: "Augmenter",
  search: "Rechercher", searchPlaceholder: "Rechercher…", filterPlaceholder: "Filtrer…", resize: "Redimensionner", breadcrumbs: "Fil d’Ariane",
  commands: "Commandes", commandPlaceholder: "Tapez une commande…", keyboardShortcuts: "Raccourcis clavier", keys: "Touches", menu: "Menu",
  appGroup: "App", keyCommands: "commandes", keyHelp: "cette aide", keyHelpCommand: "Voir les touches", keyBack: "fermer / retour", keyEsc: "Échap",
};

const current: QuagText = { ...EN };

/** Replaces some or all of the library's words (call before the first render). */
export function setQuagText(t: Partial<QuagText>) { Object.assign(current, t); }

/** The library's words as set now. */
export const qt: Readonly<QuagText> = current;
