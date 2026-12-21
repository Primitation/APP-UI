import { onCleanup, onMount, Show } from "solid-js";
import { Portal } from "solid-js/web";
import { ButtonGroup, RadioGroup } from "../molecules";
import { qt } from "../text";

export interface ConfirmDialogProps {
  open: boolean;
  title: string;
  message: string;
  confirmLabel: string;
  cancelLabel?: string;
  danger?: boolean;
  /** choices under the message ("Leave my changes on main" / "Bring my changes to tides"); the picked one is
   *  `choice`, changed by `onChoice`. Confirm acts on it. */
  choices?: string[];
  choice?: number;
  onChoice?: (i: number) => void;
  onConfirm: () => void;
  onCancel: () => void;
}

/** ELEMENT (shared) · "are you sure?". Esc and backdrop click cancel; focus starts on the safe button. */
export function ConfirmDialog(props: ConfirmDialogProps) {
  return (
    <Show when={props.open}>
      <Portal>
        <DialogBody {...props} />
      </Portal>
    </Show>
  );
}

function DialogBody(props: ConfirmDialogProps) {
  let root!: HTMLDivElement;
  const onKey = (e: KeyboardEvent) => {
    if (e.key === "Escape") { e.preventDefault(); props.onCancel(); }
    else if (e.key === "Enter" && (e.target as HTMLElement)?.matches?.("input[type=radio]")) { e.preventDefault(); props.onConfirm(); }
  };
  onMount(() => {
    document.addEventListener("keydown", onKey);
    // with choices, the picked one (arrows change it, Enter confirms); else cancel = the safe default
    (root.querySelector<HTMLInputElement>("input[type=radio]:checked") ?? root.querySelector<HTMLButtonElement>("button"))?.focus();
  });
  onCleanup(() => document.removeEventListener("keydown", onKey));
  return (
    <div class="q-backdrop" onClick={(e) => e.target === e.currentTarget && props.onCancel()}>
      <div class="q-dialog" role="alertdialog" aria-modal="true" aria-label={props.title} ref={root}>
        <h2>{props.title}</h2>
        <p class="q-t-muted" style={{ margin: 0 }}>{props.message}</p>
        <Show when={props.choices?.length}>
          <div class="q-dialog-choices">
            <RadioGroup label={props.title} column options={props.choices!} value={props.choice ?? 0} onChange={(i) => props.onChoice?.(i)} />
          </div>
        </Show>
        <div style={{ "margin-top": "24px" }}>
          <ButtonGroup
            align="end"
            buttons={[
              { label: props.cancelLabel ?? qt.cancel, kind: "ghost", onClick: props.onCancel },
              { label: props.confirmLabel, kind: props.danger ? "danger" : "primary", onClick: props.onConfirm },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
