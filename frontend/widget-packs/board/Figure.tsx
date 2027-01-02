type Props = { text: string; unit?: string; size: "main" | "large" | "row" };

/** A tall number with its unit. */
export function Figure({ text, unit, size }: Props) {
  return (
    <strong className="board-figure" data-size={size}>
      {text}
      {unit && <small>{unit}</small>}
    </strong>
  );
}
