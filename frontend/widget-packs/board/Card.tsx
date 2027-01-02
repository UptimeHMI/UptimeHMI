import type { ReactNode } from "react";
import type { Limits } from "../_shared/limits.ts";

type Props = {
  title: string;
  /** What the card says about itself, at the right of its title. */
  state?: string;
  /** Puts a lamp before the state: filled when on, a ring when off. */
  on?: boolean;
  /** Set while the value is outside its limits. */
  tone?: Limits["severity"];
  children: ReactNode;
};

/** The title, the state in words, and the content of a board widget. */
export function Card({ title, state, on, tone, children }: Props) {
  return (
    <div className="board" data-tone={tone}>
      <header className="board-head">
        <b>{title}</b>
        {state && <span data-on={on}>{state}</span>}
      </header>
      {children}
    </div>
  );
}
