import { useEffect, useState } from "react";
import { fetchPrintJobs, PrintJobSummary } from "../api/client";

export default function HistoryPage() {
  const [jobs, setJobs] = useState<PrintJobSummary[]>([]);

  useEffect(() => {
    fetchPrintJobs().then(setJobs).catch(() => setJobs([]));
  }, []);

  return (
    <section>
      <h1>Print history</h1>
      <table>
        <thead>
          <tr>
            <th>When</th>
            <th>Template</th>
            <th>State</th>
            <th>Preview</th>
          </tr>
        </thead>
        <tbody>
          {jobs.map((j) => (
            <tr key={j.id}>
              <td>{new Date(j.created_at).toLocaleString()}</td>
              <td>{j.template_id}</td>
              <td>{j.state}</td>
              <td>
                {j.preview_url ? (
                  <img src={j.preview_url} alt="" width={120} />
                ) : (
                  "—"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}