import {
  appThemeColors,
  parseTheme,
  parseThemes,
  themeIdPattern,
  type AppTheme,
  type ThemeColors,
  type ThemeFile,
} from "@uptimehmi/model/themes.ts";

/** The four built-in themes live in css/themes.css. Every JSON file in frontend/themes adds one more. */
const builtin = { light: "Light", dark: "Dark", slate: "Slate", contrast: "High contrast" };

export function themeRule(key: string, { scheme, colors }: ThemeFile): string {
  const body = appThemeColors.map((color) => `--${color}: ${colors[color]};`).join(" ");
  return `:root[data-theme="${key}"] { ${body} color-scheme: ${scheme}; }`;
}

function writeRules(id: string, rules: string[]) {
  let style = document.getElementById(id);
  if (!style) {
    style = document.createElement("style");
    style.id = id;
    document.head.append(style);
  }
  style.textContent = rules.join("\n");
}

const files = import.meta.glob<unknown>("../../../themes/[!_]*.json", {
  eager: true,
  import: "default",
});
/** A theme may bring a CSS file of the same name for what colours cannot say. */
import.meta.glob("../../../themes/[!_]*.css", { eager: true });

function loadThemes(): Record<string, string> {
  const names: Record<string, string> = { ...builtin };
  const rules: string[] = [];
  for (const [path, raw] of Object.entries(files)) {
    const id = path.split("/").at(-1)!.replace(".json", "");
    try {
      if (!themeIdPattern.test(id)) throw new Error("use a lower-case file name");
      if (Object.hasOwn(builtin, id)) throw new Error("that name is a built-in theme");
      const theme = parseTheme(raw);
      names[id] = theme.name;
      rules.push(themeRule(id, theme));
    } catch (error) {
      console.error(`Theme ${id} was skipped: ${(error as Error).message}`);
    }
  }
  if (rules.length && typeof document !== "undefined") writeRules("file-themes", rules);
  return names;
}

/** Themes that come with the app, by key. */
const themes = loadThemes();

/** The menu key of a project theme. The prefix keeps it apart from the themes that come with the app. */
export const projectThemeKey = (id: string) => `project:${id}`;

/** Every theme a panel offers: those of the app, then those of the project. */
export const themeMenu = (own: readonly AppTheme[]): Record<string, string> => ({
  ...themes,
  ...Object.fromEntries(own.map((theme) => [projectThemeKey(theme.id), theme.name])),
});

export const installProjectThemes = (own: readonly AppTheme[]) =>
  writeRules(
    "project-themes",
    own.map((theme) => themeRule(projectThemeKey(theme.id), theme)),
  );

// The last themes this panel saw, so the sign-in page and a reload keep their colours before the project arrives.
const cacheKey = (project: string | null | undefined) =>
  `uptimehmi-themes${project ? `:${project}` : ""}`;

export function rememberThemes(project: string | null | undefined, own: readonly AppTheme[]) {
  if (own.length) localStorage.setItem(cacheKey(project), JSON.stringify(own));
  else localStorage.removeItem(cacheKey(project));
}

export function rememberedThemes(project: string | null | undefined): AppTheme[] {
  try {
    return parseThemes(JSON.parse(localStorage.getItem(cacheKey(project)) ?? "[]"));
  } catch {
    return [];
  }
}

/** Reads the colours of any theme on offer, to start a new one from it. */
export function readTheme(key: string): Omit<ThemeFile, "name"> {
  const root = document.documentElement;
  const shown = root.dataset.theme;
  root.dataset.theme = key;
  const css = getComputedStyle(root);
  const colors = Object.fromEntries(
    appThemeColors.map((color) => {
      const value = css.getPropertyValue(`--${color}`).trim();
      const short = /^#([0-9a-f])([0-9a-f])([0-9a-f])$/i.exec(value);
      return [color, short ? `#${[1, 2, 3].map((i) => short[i].repeat(2)).join("")}` : value];
    }),
  ) as ThemeColors;
  const scheme = css.colorScheme === "dark" ? "dark" : "light";
  if (shown === undefined) delete root.dataset.theme;
  else root.dataset.theme = shown;
  return { scheme, colors };
}
