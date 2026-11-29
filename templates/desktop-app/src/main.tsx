/* A new Quag desktop app. Read APP-UI/DESIGN.md (§8 desktop) and STRUCTURE.md before adding UI.
 * Levels: atoms → molecules (from quag-solid = src/quag/) → elements (src/elements.tsx) → pages (src/pages/). */
import "./quag/quag.css"; // the app's own copy of Quag (src/quag/)
import { render } from "solid-js/web";
import { HomePage } from "./pages/HomePage";

render(() => <HomePage />, document.getElementById("root")!);
