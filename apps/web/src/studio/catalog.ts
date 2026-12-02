import type { TemplateDetail, TemplateSummary } from "../api/client";

export type Choice = { id: string; name: string };
export type Category = {
  id: string;
  name: string;
  description: string;
  choices: Choice[];
};

export const categories: Category[] = [
  {
    id: "assets", name: "Asset labels",
    description: "One set of machine details. Six ways to style it.",
    choices: [
      { id: "computers.asset-standard", name: "Computer asset label" },
      { id: "computers.badge", name: "Spec badge" },
      { id: "computers.field-notes", name: "Field notes" },
      { id: "computers.plate", name: "Asset plate" },
      { id: "computers.poster", name: "Poster" },
      { id: "computers.ticket", name: "Ticket" },
    ],
  },
  {
    id: "dogs", name: "Dog stickers",
    description: "Choose your words, then try a different dog sticker style.",
    choices: ["cartoon", "charcoal", "engraving", "newspaper", "photo"].map((style) => ({
      id: `dogs.${style}`, name: style.charAt(0).toUpperCase() + style.slice(1),
    })),
  },
  {
    id: "label", name: "Label",
    description: "Leftovers, parts and bins, found items, ports, and projects.",
    choices: [
      { id: "kitchen.food", name: "Leftovers" },
      { id: "lab.bin", name: "Parts / bin" },
      { id: "lab.if-found", name: "Found" },
      { id: "lab.port", name: "Port" },
      { id: "notes.project", name: "Project" },
    ],
  },
  {
    id: "list", name: "List",
    description: "Grocery lists, tasks, ideas, and checklists with room to write.",
    choices: [
      { id: "kitchen.grocery", name: "Grocery list" },
      { id: "lists.tasks", name: "Tasks" },
      { id: "lists.ideas", name: "Ideas" },
      { id: "notes.checklist", name: "Checklist" },
    ],
  },
  {
    id: "inspiration", name: "Inspiration",
    description: "Mix your favorite reminders on one sticker. Add your own words.",
    choices: [{ id: "inspiration.collection", name: "Reminders" }],
  },
  {
    id: "panel", name: "Panel",
    description: "Choose one or more house panels, or build a custom directory.",
    choices: [
      ...["00", "01", "02", "03"].map((n) => ({ id: `panel.house-ep-${n}`, name: `EP-${n}` })),
      { id: "panel.breakers", name: "Custom panel" },
    ],
  },
  {
    id: "journal", name: "Journal",
    description: "Build journaling labels with prompts, your own text, and icons.",
    choices: [{ id: "journal.labels", name: "Journal labels" }],
  },
];

export function categoryForTemplate(id: string): Category | undefined {
  const legacyCategory = id === "notes.shout" ? "inspiration" : id === "notes.ideas" ? "list" : null;
  return categories.find((category) => category.id === legacyCategory
    || category.choices.some((choice) => choice.id === id));
}

export function availableCategories(templates: TemplateSummary[]): Category[] {
  const ids = new Set(templates.map((template) => template.id));
  return categories.map((category) => ({
    ...category, choices: category.choices.filter((choice) => ids.has(choice.id)),
  })).filter((category) => category.choices.length > 0);
}

export const assetFields = [
  ["hostname", "Hostname"], ["ip", "IP address"], ["manufacturer", "Manufacturer"],
  ["model", "Model"], ["cpu", "CPU"], ["ram", "RAM"], ["os_role", "OS / role"],
  ["location", "Location"], ["subtitle", "Subtitle"], ["banner", "Banner"],
  ["tag", "Tag"], ["qr", "QR content"],
].map(([key, label]) => ({ key, label, type: "text" }));

// Derive each layout's aliases from the same canonical machine fields every time.
export function assetRenderData(data: Record<string, unknown>): Record<string, unknown> {
  const hostname = String(data.hostname ?? "");
  const parts = hostname.match(/^(.*?)[- ]?(\d+)$/);
  return {
    ...data,
    maker_model: [data.manufacturer, data.model].filter(Boolean).join(" "),
    cpu_short: data.cpu,
    ram_role: [data.ram, data.os_role].filter(Boolean).join(" · "),
    spec_line: [data.cpu, data.ram, data.os_role].filter(Boolean).join(" | "),
    poster_kicker: parts ? parts[1].toUpperCase() : "MACHINE",
    poster_mark: parts ? parts[2] : hostname,
    qr: data.qr ?? hostname,
  };
}

export function initialAssetData(detail: TemplateDetail): Record<string, unknown> {
  return { ...detail.sample_data, subtitle: "a 1fern machine", banner: "1fern", tag: "SERVER", qr: null };
}
