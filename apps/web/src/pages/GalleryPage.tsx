import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchTemplates, TemplateSummary } from "../api/client";
import { availableCategories, categoryForTemplate } from "../studio/catalog";

export default function GalleryPage() {
  const [items, setItems] = useState<TemplateSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTemplates().then(setItems).catch((e) => setError(String(e)));
  }, []);

  if (error) return <p role="alert">{error}</p>;
  if (!items) return <p>Loading categories…</p>;
  const extras = items.filter((item) => !categoryForTemplate(item.id));

  return (
    <section>
      <h1>What would you like to make?</h1>
      <p className="muted">Choose a category, make it yours, then pick a style.</p>
      <div className="card-grid">
        {availableCategories(items).map((category) => (
          <Link key={category.id} className="card category-card" to={`/studio/${category.id}`}>
            <img src={items.find((item) => item.id === category.choices[0].id)?.thumbnail_url} alt="" />
            <h2>{category.name}</h2>
            <p className="muted">{category.description}</p>
            <span className="choice-summary">{category.choices.map((choice) => choice.name).join(" · ")}</span>
          </Link>
        ))}
      </div>
      {extras.length > 0 && (
        <>
          <h2>More templates</h2>
          <div className="card-grid">
            {extras.map((template) => (
              <Link key={template.id} className="card category-card" to={`/edit/${template.id}`}>
                <img src={template.thumbnail_url} alt="" />
                <h3>{template.name}</h3>
                <p className="muted">{template.description}</p>
              </Link>
            ))}
          </div>
        </>
      )}
    </section>
  );
}
