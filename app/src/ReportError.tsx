import { type FormEvent, useRef, useState } from "react";
import type { Place } from "./places";
import { LONGEST_REPORT, type Sent, sendReport } from "./report";

const KEPT = "What you typed is still here.";
const MESSAGES: Record<Exclude<Sent, "sent">, string> = {
  offline: `You are offline, so your report was not sent. ${KEPT} Try again once you are connected.`,
  "not set up": `Reports are not set up yet, so yours was not sent. ${KEPT}`,
  "too many": `Too many reports were sent recently, so yours was not. ${KEPT} Try again in an hour.`,
  unsure: `Something went wrong, so your report may not have been sent. ${KEPT} Check your connection and try again.`,
};

/** The link at the end of a place, and the box for saying what is wrong with it. */
export function ReportError({ place }: { place: Place }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const textarea = useRef<HTMLTextAreaElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const [text, setText] = useState(""); // kept if the box is closed by mistake
  const [state, setState] = useState<"writing" | "sending" | "sent">("writing");
  const [message, setMessage] = useState("");

  async function send(event: FormEvent) {
    event.preventDefault();
    if (state === "sending") return;
    if (!text.trim()) {
      setMessage("Type what is wrong first.");
      textarea.current?.focus();
      return;
    }
    setState("sending");
    setMessage("Sending…");
    const sent = await sendReport(place, text);
    if (sent !== "sent") {
      setState("writing");
      setMessage(MESSAGES[sent]);
      return;
    }
    close.current?.focus(); // the Send button is about to go
    setText("");
    setState("sent");
    setMessage("Thank you. Your report was sent.");
  }

  function closed() {
    if (state === "sending") return; // its answer shows if the box is opened again
    setState("writing");
    setMessage("");
  }

  return (
    <>
      <button className="report" aria-haspopup="dialog" onClick={() => dialog.current?.showModal()}>
        Report an error
      </button>
      <dialog ref={dialog} aria-labelledby="report-heading" onClose={closed}>
        <h2 id="report-heading">Report an error about {place.name}</h2>
        <form onSubmit={send} hidden={state === "sent"}>
          <label htmlFor="report">What is wrong, and what is right?</label>
          <textarea
            id="report"
            ref={textarea}
            rows={5}
            maxLength={LONGEST_REPORT}
            aria-describedby="report-note"
            readOnly={state === "sending"}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
          <p id="report-note" className="note">
            Up to {LONGEST_REPORT.toLocaleString("en-SG")} characters. Leave out names, contact details and anything else
            personal. Your report is kept privately on GitHub, without your IP address. We cannot reply to it.
          </p>
          <button aria-disabled={state === "sending"}>Send</button>
        </form>
        <p role="status">{message}</p>
        <button ref={close} onClick={() => dialog.current?.close()}>
          {state === "writing" ? "Cancel" : "Close"}
        </button>
      </dialog>
    </>
  );
}
