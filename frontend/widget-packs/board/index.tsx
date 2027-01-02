import "./board.css";
import "./rows.css";
import "./vessel.css";
import { equipment } from "./Equipment.tsx";
import { mainReading } from "./MainReading.tsx";
import { rows } from "./Rows.tsx";
import { vessel } from "./Vessel.tsx";

/** Board cards: tall numbers and filled shapes, for a page read from across the room. */
export default [mainReading, vessel, equipment, rows];
