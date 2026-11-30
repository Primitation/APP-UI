import { Show } from "solid-js";
import { Spinner, Status, Text } from "../atoms";
import { ButtonGroup, type StepSpec, StepList } from "../molecules";
import { type LogEntry, LogViewer } from "./LogViewer";
import { qt } from "../text";

/**
 * ELEMENT (shared) · a running job (deploy, backup, migration): steps, its live output, then Cancel or Retry.
 * A zone of the page, not a modal: the app stays usable while it runs.
 */
export function RunProgress(props: { steps: StepSpec[]; output: LogEntry[]; onCancel?: () => void; onRetry?: () => void; onRollback?: () => void; onClose?: () => void }) {
  const failed = () => props.steps.some((s) => s.state === "failed");
  const finished = () => props.steps.every((s) => s.state === "done" || s.state === "skipped");
  return (
    <div class="q-runprog">
      <StepList steps={props.steps} inline />
      <LogViewer lines={props.output} />
      <footer>
        <Show when={failed()} fallback={<Show when={finished()} fallback={<><Spinner /><Text tone="muted">running</Text></>}><Status kind="ok">done</Status></Show>}>
          <Status kind="err">failed</Status>
        </Show>
        <span style={{ "margin-left": "auto" }}>
          <ButtonGroup align="end" buttons={failed()
            ? [{ label: qt.rollBack, onClick: props.onRollback }, { label: qt.retry, kind: "primary", onClick: props.onRetry }]
            : finished() ? [{ label: qt.close, kind: "primary", onClick: props.onClose }] : [{ label: qt.cancel, onClick: props.onCancel }]} />
        </span>
      </footer>
    </div>
  );
}
