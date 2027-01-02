import { useState } from "react";
import type { Alarm } from "@uptimehmi/model/records.ts";
import { stamp, time } from "@uptimehmi/model/time.ts";
import { alarmListRows } from "../../layout/alarmList.ts";

export type Ack = (id: number) => Promise<void>;

export function AlarmList({
  maxRows,
  alarms,
  ack,
}: {
  maxRows: number;
  alarms: Alarm[];
  ack?: Ack;
}) {
  const [unackedOnly, setUnackedOnly] = useState(false);
  const [sending, setSending] = useState<ReadonlySet<number>>(() => new Set());
  const { active, unacked, shown } = alarmListRows(alarms, unackedOnly);
  const hidden = shown.length - maxRows;
  const readOnly = ack ? undefined : "Your account cannot acknowledge alarms";

  // The shell reports rejections, such as another panel acknowledging first.
  function send(ids: number[]) {
    if (!ack) return;
    setSending((prev) => new Set([...prev, ...ids]));
    void Promise.allSettled(ids.map((id) => ack(id))).then(() =>
      setSending((prev) => new Set([...prev].filter((id) => !ids.includes(id)))),
    );
  }

  return (
    <>
      <div className="sb-alarmlist-bar" role="toolbar" aria-label="Alarm filter">
        <button type="button" aria-pressed={!unackedOnly} onClick={() => setUnackedOnly(false)}>
          All
        </button>
        <button type="button" aria-pressed={unackedOnly} onClick={() => setUnackedOnly(true)}>
          Unacked
        </button>
        {unacked.length > 0 && (
          <button
            type="button"
            className="sb-alarmlist-ackall"
            title={readOnly}
            disabled={!ack || unacked.every((a) => sending.has(a.id))}
            onClick={() => send(unacked.map((a) => a.id))}
          >
            Ack all
          </button>
        )}
      </div>
      {!shown.length ? (
        <p className="sb-extra-empty">
          {active.length ? "All alarms acknowledged" : "No active alarms"}
        </p>
      ) : (
        <ul className="sb-alarmlist" aria-live="polite">
          {shown.slice(0, maxRows).map((a) => {
            const acked = a.ackAt !== null;
            return (
              <li key={a.id} data-severity={a.severity} data-acked={acked || undefined}>
                <span className="sb-badge" data-tone={acked ? "muted" : "alert"}>
                  {acked ? "Acked" : "Active"}
                </span>
                <span className="sb-alarmlist-name">
                  {a.label}
                  {a.ackAt !== null && (
                    <small title={stamp(a.ackAt)}>
                      Acked by {a.ackBy} · {time(a.ackAt)}
                    </small>
                  )}
                </span>
                <small>{a.severity}</small>
                {!acked && (
                  <button
                    type="button"
                    aria-label={`Acknowledge ${a.label} #${a.id}`}
                    title={readOnly}
                    disabled={!ack || sending.has(a.id)}
                    onClick={() => send([a.id])}
                  >
                    Ack
                  </button>
                )}
              </li>
            );
          })}
          {hidden > 0 && <li className="sb-note">+{hidden} more</li>}
        </ul>
      )}
    </>
  );
}
