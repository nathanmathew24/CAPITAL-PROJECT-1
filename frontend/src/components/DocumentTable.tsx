import type { Document } from "../types";

const TONE: Record<Document["status"], string> = {
  verified: "ok",
  expired: "bad",
  expiring_soon: "warn",
  missing: "bad",
  rejected: "bad",
  pending_review: "warn",
};

export function DocumentTable({ documents }: { documents: Document[] }) {
  if (documents.length === 0) {
    return (
      <div className="panel__body">
        <p className="empty">No documents on file for this customer.</p>
      </div>
    );
  }

  return (
    <div className="table-scroll">
      <table className="doc-table">
        <caption className="sr-only">Customer documents and their status</caption>
        <thead>
          <tr>
            <th scope="col">Document</th>
            <th scope="col">Status</th>
            <th scope="col">Uploaded</th>
            <th scope="col">Expires</th>
          </tr>
        </thead>
        <tbody>
          {documents.map((d) => (
            <tr key={d.document_id}>
              <th scope="row">{d.document_type.replace(/_/g, " ")}</th>
              <td>
                {/* Status is conveyed by text, not colour alone. */}
                <span className={`pill pill--${TONE[d.status]}`}>
                  {d.status.replace(/_/g, " ")}
                </span>
              </td>
              <td className="mono">{d.uploaded_at ?? "—"}</td>
              <td className="mono">{d.expiry_date ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
