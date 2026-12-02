import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ComputerRecord, createPrintJob, fetchComputers, fetchPrinters, PrinterOption,
  fetchTemplate, fetchTemplates, previewRender, TemplateDetail,
} from "../api/client";
import {
  assetFields, assetRenderData, availableCategories, categories, categoryForTemplate, initialAssetData,
} from "../studio/catalog";
import EntryPicker, { StickerEntry } from "../studio/EntryPicker";

function fieldInput(
  field: Record<string, unknown>, value: unknown, onChange: (key: string, v: unknown) => void
) {
  const key = String(field.key);
  const label = String(field.label ?? key);
  const type = String(field.type);
  if (type === "bool") return (
    <label key={key} className="check-choice">
      <input aria-label={label} type="checkbox" checked={Boolean(value)} onChange={(e) => onChange(key, e.target.checked)} />
      {label}
    </label>
  );
  if (type === "enum" && Array.isArray(field.options)) return (
    <label key={key}>{label}
      <select aria-label={label} value={String(value ?? "")} onChange={(e) => onChange(key, e.target.value)}>
        {(field.options as string[]).map((o) => <option key={o} value={o}>{o}</option>)}
      </select>
    </label>
  );
  if (type === "multiline") return (
    <label key={key}>{label}
      <textarea aria-label={label} rows={8} value={String(value ?? "")} onChange={(e) => onChange(key, e.target.value)} />
    </label>
  );
  return (
    <label key={key}>{label}
      <input aria-label={label} type={type === "number" ? "number" : type === "date" ? "date" : "text"}
        value={String(value ?? "")} onChange={(e) => onChange(key, e.target.value)} />
    </label>
  );
}

type Preview = { id: string; name: string; url?: string; error?: string };

// Route changes get fresh editor state; switching a style stays inside this editor.
export default function EditorPage() {
  const { categoryId, templateId } = useParams();
  return <CategoryEditor key={categoryId ?? templateId} categoryId={categoryId} templateId={templateId} />;
}

function CategoryEditor({ categoryId, templateId }: { categoryId?: string; templateId?: string }) {
  const category = categories.find((item) => item.id === categoryId) ?? categoryForTemplate(templateId ?? "");
  const [details, setDetails] = useState<Record<string, TemplateDetail>>({});
  const [choices, setChoices] = useState<Array<{ id: string; name: string }>>([]);
  const [activeId, setActiveId] = useState("");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [drafts, setDrafts] = useState<Record<string, Record<string, unknown>>>({});
  const [shared, setShared] = useState<Record<string, unknown>>({});
  const [previewResult, setPreviewResult] = useState<{ key: string; items: Preview[] }>({ key: "", items: [] });
  const [loadError, setLoadError] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [printers, setPrinters] = useState<PrinterOption[]>([]);
  const [printerId, setPrinterId] = useState("virtual:default");
  const [computers, setComputers] = useState<ComputerRecord[]>([]);
  const [printing, setPrinting] = useState(false);
  const printingRef = useRef(false);
  const asset = category?.id === "assets";
  const panel = category?.id === "panel";
  const sharedFields = asset || category?.id === "dogs" || category?.id === "list";

  useEffect(() => {
    let current = true;
    async function load() {
      const templates = await fetchTemplates();
      const available = category ? availableCategories(templates).find((item) => item.id === category.id)?.choices
        : templates.filter((item) => item.id === templateId).map(({ id, name }) => ({ id, name }));
      if (!available?.length) throw new Error("This category is unavailable.");
      const loaded = await Promise.all(available.map((choice) => fetchTemplate(choice.id)));
      if (!current) return;
      const byId = Object.fromEntries(loaded.map((detail) => [detail.id, detail]));
      const firstId = available.some((choice) => choice.id === templateId) ? templateId! : available[0].id;
      setDetails(byId);
      setChoices(available);
      setActiveId(firstId);
      setSelectedIds([firstId]);
      if (asset) setShared(initialAssetData(byId["computers.asset-standard"] ?? loaded[0]));
    }
    load().catch((error) => { if (current) setLoadError(String(error)); });
    return () => { current = false; };
  }, [category?.id, templateId, asset]);

  useEffect(() => {
    fetchPrinters().then(setPrinters).catch(() =>
      setPrinters([{ id: "virtual:default", name: "Virtual printer", kind: "virtual" }]));
    if (asset) fetchComputers().then(setComputers).catch(() => setComputers([]));
  }, [asset]);

  const detail = details[activeId];
  const data = useMemo(() => ({ ...detail?.sample_data, ...drafts[activeId], ...(sharedFields ? shared : {}) }),
    [detail, drafts, activeId, sharedFields, shared]);
  const visibleFields = useMemo(() => {
    const fields = asset ? assetFields : detail?.fields ?? [];
    return fields.filter((field) => {
      const key = String(field.key);
      if (key.startsWith("label_") || key.startsWith("row_") || field.type === "repeating_group") return false;
      const condition = field.show_when as Record<string, unknown> | undefined;
      return !condition || Object.entries(condition).every(([key, value]) => data[key] === value);
    });
  }, [asset, detail, data]);

  const requests = useMemo(() => {
    const ids = panel ? selectedIds : activeId ? [activeId] : [];
    return ids.map((id) => {
      const values = { ...details[id].sample_data, ...drafts[id], ...(sharedFields ? shared : {}) };
      return { id, name: choices.find((choice) => choice.id === id)?.name ?? details[id].name,
        data: asset ? assetRenderData(values) : values };
    });
  }, [panel, selectedIds, activeId, details, drafts, sharedFields, shared, choices, asset]);

  const previewKey = JSON.stringify(requests);
  // Invalidate the preview during the edit render itself, before effects run.
  const previews = previewResult.key === previewKey
    ? previewResult.items : requests.map(({ id, name }) => ({ id, name } as Preview));

  useEffect(() => {
    let current = true;
    setPreviewResult({ key: previewKey, items: requests.map(({ id, name }) => ({ id, name })) });
    const timer = setTimeout(() => {
      Promise.all(requests.map(async (request) => {
        try {
          const result = await previewRender(request.id, request.data);
          return { id: request.id, name: request.name, url: result.preview_url };
        } catch (error) {
          return { id: request.id, name: request.name, error: String(error) };
        }
      })).then((results) => { if (current) setPreviewResult({ key: previewKey, items: results }); });
    }, 350);
    return () => { current = false; clearTimeout(timer); };
  }, [requests, previewKey]);

  function change(key: string, value: unknown) {
    setStatus(null);
    if (sharedFields) setShared((previous) => ({ ...previous, [key]: value }));
    else setDrafts((previous) => ({ ...previous, [activeId]: { ...previous[activeId], [key]: value } }));
  }

  if (loadError) return <p role="alert">{loadError} <Link to="/">Back to categories</Link></p>;
  if (!detail) return <p>Loading…</p>;
  const composition = category?.id === "journal" || category?.id === "inspiration" ? category.id : null;
  const emptyEntries = composition && (!Array.isArray(data.entries) || data.entries.length === 0);
  const previewReady = requests.length > 0 && previews.length === requests.length && previews.every((preview) => preview.url);

  return (
    <section>
      <Link to="/">← All categories</Link>
      <h1>{category?.name ?? detail.name}</h1>
      <p className="muted">{category?.description ?? detail.description}</p>
      <div className="editor-layout">
        <div className="editor-form">
          {panel && (
            <fieldset disabled={printing}>
              <legend>Panels to include</legend>
              {choices.map((choice) => (
                <label className="check-choice" key={choice.id}>
                  <input type="checkbox" checked={selectedIds.includes(choice.id)} onChange={(event) => {
                    const ids = event.target.checked ? [...selectedIds, choice.id] : selectedIds.filter((id) => id !== choice.id);
                    setSelectedIds(ids);
                    if (event.target.checked) setActiveId(choice.id);
                    else if (activeId === choice.id && ids.length) setActiveId(ids[0]);
                    setStatus(null);
                  }} />
                  {choice.name}
                </label>
              ))}
              {selectedIds.length > 0 && <label>Edit panel
                <select aria-label="Edit panel" value={activeId} onChange={(e) => setActiveId(e.target.value)}>
                  {choices.filter((choice) => selectedIds.includes(choice.id)).map((choice) =>
                    <option key={choice.id} value={choice.id}>{choice.name}</option>)}
                </select>
              </label>}
            </fieldset>
          )}
          {asset && computers.length > 0 && (
            <label>Machine
              <select aria-label="Machine" value="" onChange={(e) => {
                const record = computers.find((computer) => computer.id === e.target.value);
                if (!record) return;
                // Inventory records also contain layout aliases; canonical fields own the form.
                const canonical: Record<string, unknown> = Object.fromEntries(assetFields.filter((field) => field.key in record.fields)
                  .map((field) => [field.key, record.fields[field.key]]));
                if (canonical.qr === canonical.hostname) canonical.qr = null;
                setShared((previous) => ({ ...previous, ...canonical }));
                setStatus(null);
              }}>
                <option value="">Choose a machine…</option>
                {computers.map((computer) => <option key={computer.id} value={computer.id}>{computer.name}</option>)}
              </select>
            </label>
          )}
          {(!panel || selectedIds.length > 0) && (
            <fieldset disabled={printing} className="data-fields">
              <legend>{asset ? "Machine details" : "Your content"}</legend>
              {visibleFields.map((field) => fieldInput(field, asset && field.key === "qr" ? data.qr ?? data.hostname : data[String(field.key)], change))}
              {composition && <EntryPicker kind={composition} entries={(data.entries ?? []) as StickerEntry[]}
                onChange={(entries) => change("entries", entries)} />}
            </fieldset>
          )}
          {!panel && choices.length > 1 && (
            <fieldset disabled={printing}>
              <legend>{asset || category?.id === "dogs" ? "Style" : "Options"}</legend>
              {asset && <p className="muted">Try each style. Your machine details stay the same.</p>}
              <div className="style-options">
                {choices.map((choice) => <button type="button" key={choice.id}
                  className={choice.id === activeId ? "selected" : "secondary"} aria-pressed={choice.id === activeId}
                  onClick={() => { setActiveId(choice.id); setStatus(null); }}>{choice.name}</button>)}
              </div>
            </fieldset>
          )}
          {category?.id === "list" && <p className="muted">One item per line, up to 24 rows. Start with [x] to check it; leave a blank line for handwriting.</p>}
          <label>Printer
            <select aria-label="Printer" value={printerId} disabled={printing} onChange={(e) => setPrinterId(e.target.value)}>
              {printers.map((printer) => <option key={printer.id} value={printer.id}>{printer.name}</option>)}
            </select>
          </label>
          <button type="button" disabled={printing || !previewReady || Boolean(emptyEntries)} onClick={async () => {
            if (printingRef.current) return;
            printingRef.current = true;
            setPrinting(true);
            let completed = 0;
            try {
              for (const request of requests) {
                setStatus(`Printing ${request.name} (${completed + 1} of ${requests.length})…`);
                const job = await createPrintJob(request.id, request.data, undefined, printerId);
                if (job.error || job.state !== "CONFIRMED") {
                  throw new Error(`${request.name}: ${job.state}${job.error ? ` (${job.error})` : ""}`);
                }
                completed++;
              }
              setStatus(`${completed} print job${completed === 1 ? "" : "s"} confirmed.`);
            } catch (error) {
              setStatus(`${completed} of ${requests.length} confirmed. ${String(error)}. Printing stopped; review print history before retrying.`);
            } finally {
              printingRef.current = false;
              setPrinting(false);
            }
          }}>{printing ? "Printing…" : panel ? `Print selected panels (${requests.length})` : "Print"}</button>
          {status && <p role="status">{status}</p>}
        </div>
        <div className="preview-pane" aria-live="polite">
          <h2>{panel ? "Selected panels" : "Preview"}</h2>
          {emptyEntries ? <p className="muted">Choose a label or add your own to start your sticker.</p> :
            previews.length === 0 ? <p className="muted">Choose at least one panel to preview and print.</p> :
            previews.map((preview) => <div key={preview.id} className="preview-item">
              <h3>{preview.name}</h3>
              {preview.url ? <img src={preview.url} alt={`${preview.name} preview`} /> :
                preview.error ? <p role="alert">{preview.error}</p> : <p className="muted">Rendering…</p>}
            </div>)}
        </div>
      </div>
    </section>
  );
}
