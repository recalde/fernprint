export type TemplateSummary = {
  id: string;
  name: string;
  description: string;
  category: string;
  tags: string[];
  template_version: string;
  thumbnail_url: string;
};

export type TemplateDetail = TemplateSummary & {
  fields: Array<Record<string, unknown>>;
  sample_data: Record<string, unknown>;
  styles: string[];
};

export type PrintJobSummary = {
  id: string;
  template_id: string;
  template_version: string;
  state: string;
  printer_id: string;
  copy_count: number;
  created_at: string;
  preview_url: string | null;
  error: string | null;
};

const base = "";

export async function fetchTemplates(): Promise<TemplateSummary[]> {
  const res = await fetch(`${base}/api/v1/templates`);
  if (!res.ok) throw new Error("templates failed");
  return res.json();
}

export async function fetchTemplate(id: string): Promise<TemplateDetail> {
  const res = await fetch(`${base}/api/v1/templates/${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error("template not found");
  return res.json();
}

export async function previewRender(
  templateId: string,
  data: Record<string, unknown>
): Promise<{ preview_url: string }> {
  const res = await fetch(`${base}/api/v1/render/preview`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ template_id: templateId, data }),
  });
  if (!res.ok) throw new Error(await errorMessage(res, "Preview failed"));
  return res.json();
}

export type PrinterOption = { id: string; name: string; kind: string };

export type ComputerRecord = {
  id: string;
  name: string;
  fields: Record<string, string>;
};

export async function fetchComputers(): Promise<ComputerRecord[]> {
  const res = await fetch(`${base}/api/v1/computers`);
  if (!res.ok) throw new Error("computers failed");
  return res.json();
}

export async function fetchPrinters(): Promise<PrinterOption[]> {
  const res = await fetch(`${base}/api/v1/printers`);
  if (!res.ok) throw new Error("printers failed");
  return res.json();
}

export async function createPrintJob(
  templateId: string,
  data: Record<string, unknown>,
  idempotencyKey?: string,
  printerId?: string
): Promise<PrintJobSummary> {
  const res = await fetch(`${base}/api/v1/print-jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      template_id: templateId,
      data,
      idempotency_key: idempotencyKey,
      printer_id: printerId,
    }),
  });
  if (!res.ok) throw new Error(await errorMessage(res, "Print job failed"));
  return res.json();
}

export async function fetchPrintJobs(): Promise<PrintJobSummary[]> {
  const res = await fetch(`${base}/api/v1/print-jobs`);
  if (!res.ok) throw new Error("jobs failed");
  return res.json();
}

async function errorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : fallback;
  } catch {
    return fallback;
  }
}
