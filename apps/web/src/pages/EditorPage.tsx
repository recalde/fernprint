import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import {
  ComputerRecord,
  createPrintJob,
  fetchComputers,
  fetchPrinters,
  PrinterOption,
  fetchTemplate,
  previewRender,
  TemplateDetail,
} from "../api/client";

function fieldInput(
  field: Record<string, unknown>,
  value: unknown,
  onChange: (key: string, v: unknown) => void
) {
  const key = String(field.key);
  const label = String(field.label ?? key);
  const type = String(field.type);
  if (type === "bool") {
    return (
      <label key={key}>
        <input
          type="checkbox"
          checked={Boolean(value)}
          onChange={(e) => onChange(key, e.target.checked)}
        />{" "}
        {label}
      </label>
    );
  }
  if (type === "enum" && Array.isArray(field.options)) {
    return (
      <label key={key}>
        {label}
        <select value={String(value ?? "")} onChange={(e) => onChange(key, e.target.value)}>
          {(field.options as string[]).map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>
      </label>
    );
  }
  if (type === "multiline") {
    return (
      <label key={key}>
        {label}
        <textarea
          rows={3}
          value={String(value ?? "")}
          onChange={(e) => onChange(key, e.target.value)}
        />
      </label>
    );
  }
  return (
    <label key={key}>
      {label}
      <input
        type={type === "number" ? "number" : type === "date" ? "date" : "text"}
        value={String(value ?? "")}
        onChange={(e) => onChange(key, e.target.value)}
      />
    </label>
  );
}

export default function EditorPage() {
  const { templateId = "" } = useParams();
  const [detail, setDetail] = useState<TemplateDetail | null>(null);
  const [data, setData] = useState<Record<string, unknown>>({});
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [printers, setPrinters] = useState<PrinterOption[]>([]);
  const [printerId, setPrinterId] = useState("virtual:default");
  const [computers, setComputers] = useState<ComputerRecord[]>([]);
  const [printing, setPrinting] = useState(false);
  const printingRef = useRef(false);

  useEffect(() => {
    fetchPrinters()
      .then(setPrinters)
      .catch(() => setPrinters([{ id: "virtual:default", name: "Virtual printer", kind: "virtual" }]));
  }, []);

  useEffect(() => {
    if (detail?.category !== "computers") return;
    fetchComputers().then(setComputers).catch(() => setComputers([]));
  }, [detail?.category]);

  useEffect(() => {
    fetchTemplate(templateId).then((d) => {
      setDetail(d);
      setData({ ...d.sample_data });
    });
  }, [templateId]);

  const visibleFields = useMemo(() => {
    if (!detail) return [];
    return detail.fields.filter((f) => {
      if (f.key.startsWith("label_") || f.key.startsWith("row_")) return false;
      const sw = f.show_when as Record<string, unknown> | undefined;
      if (!sw) return true;
      return Object.entries(sw).every(([k, v]) => data[k] === v);
    });
  }, [detail, data]);

  useEffect(() => {
    if (!detail) return;
    const t = setTimeout(() => {
      previewRender(templateId, data)
        .then((r) => setPreviewUrl(r.preview_url))
        .catch(() => setPreviewUrl(null));
    }, 350);
    return () => clearTimeout(t);
  }, [detail, data, templateId]);

  if (!detail) return <p>Loading…</p>;

  return (
    <section>
      <h1>{detail.name}</h1>
      <div className="editor-layout">
        <div>
          {detail.category === "computers" && computers.length > 0 && (
            <label>
              Machine
              <select
                value=""
                onChange={(e) => {
                  const record = computers.find((c) => c.id === e.target.value);
                  if (!record) return;
                  setData((prev) => ({ ...prev, ...record.fields }));
                }}
              >
                <option value="">Choose a machine…</option>
                {computers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {visibleFields.map((f) =>
            fieldInput(f, data[String(f.key)], (k, v) =>
              setData((prev) => ({ ...prev, [k]: v }))
            )
          )}
          <label>
            Printer
            <select value={printerId} onChange={(e) => setPrinterId(e.target.value)}>
              {printers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            disabled={printing}
            onClick={async () => {
              if (printingRef.current) return;
              printingRef.current = true;
              setPrinting(true);
              setStatus("Printing…");
              try {
                const job = await createPrintJob(templateId, data, undefined, printerId);
                setStatus(`Job ${job.id} → ${job.state}${job.error ? ` (${job.error})` : ""}`);
              } finally {
                printingRef.current = false;
                setPrinting(false);
              }
            }}
          >
            {printing ? "Printing…" : "Print"}
          </button>
          {status && <p className="muted">{status}</p>}
        </div>
        <div className="preview-pane">
          <h2>Preview</h2>
          {previewUrl ? (
            <img src={previewUrl} alt="Label preview" />
          ) : (
            <p className="muted">Rendering…</p>
          )}
        </div>
      </div>
    </section>
  );
}