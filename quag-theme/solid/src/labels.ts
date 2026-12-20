/** Labels: colors people pick to mark their own things (a repository, a project, a tag), the same eight in every
 *  stack (core `quag_label_*`). An app saves the NAME; the color comes from `--q-series-<n>` in quag.css, drawn by
 *  the LabelDot atom. A dot always sits next to a name: the color never carries meaning alone. */
export const LABELS = ["blue", "purple", "green", "yellow", "steel", "pink", "teal", "sand"] as const;
export type LabelName = (typeof LABELS)[number];

/** "pink" for 5 ("" when out of range). */
export const labelName = (i: number): string => LABELS[i] ?? "";
/** The label with this name (any case), -1 when there is none. */
export const labelOf = (name: string): number => LABELS.indexOf(name.toLowerCase() as LabelName);
