import { useEffect, useState } from "react";
import { fetchTemplates, TemplateSummary } from "../api/client";

type Props = { onEdit: (id: string) => void };

export default function GalleryPage({ onEdit }: Props) {
  const [items, setItems] = useState<TemplateSummary[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTemplates()
      .then(setItems)
      .catch((e) => setError(String(e)));
  }, []);

  if (error) return <p>{error}</p>;

  return (
    <section>
      <h1>Template gallery</h1>
      <p className="muted">Prototype on devlab-01 — virtual printer only.</p>
      <div className="card-grid">
        {items.map((t) => (
          <article key={t.id} className="card" onClick={() => onEdit(t.id)}>
            <img src={t.thumbnail_url} alt={t.name} />
            <h3>{t.name}</h3>
            <p className="muted">{t.description}</p>
          </article>
        ))}
      </div>
    </section>
  );
}