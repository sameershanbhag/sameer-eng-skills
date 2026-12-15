const RESET = "\x1b[0m";
const COLORS = ["\x1b[96m", "\x1b[93m", "\x1b[95m", "\x1b[92m", "\x1b[94m", "\x1b[91m"];

const LINES = [
  "███████╗ █████╗ ███╗   ███╗███████╗███████╗██████╗ ",
  "██╔════╝██╔══██╗████╗ ████║██╔════╝██╔════╝██╔══██╗",
  "███████╗███████║██╔████╔██║█████╗  █████╗  ██████╔╝",
  "╚════██║██╔══██║██║╚██╔╝██║██╔══╝  ██╔══╝  ██╔══██╗",
  "███████║██║  ██║██║ ╚═╝ ██║███████╗███████╗██║  ██║",
  "╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝",
];

const SLICES = [
  [0, 8],
  [8, 16],
  [16, 27],
  [27, 35],
  [35, 43],
  [43, 51],
];

export function wordmark() {
  const colored = LINES.map((line) =>
    SLICES.map(([start, end], i) => `${COLORS[i]}${line.slice(start, end)}${RESET}`).join(""),
  );
  const width = LINES[0].length;
  const sub = "skills";
  const pad = " ".repeat(Math.max(0, Math.floor((width - sub.length) / 2)));
  return [...colored, `${pad}${sub}`, ""].join("\n");
}
