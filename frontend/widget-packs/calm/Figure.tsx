type Props = { text: string; unit?: string };

/** A large light number with its unit. The size comes from --calm-size. */
export function Figure({ text, unit }: Props) {
  return (
    <strong className="calm-figure">
      {text}
      {unit && <small>{unit}</small>}
    </strong>
  );
}
