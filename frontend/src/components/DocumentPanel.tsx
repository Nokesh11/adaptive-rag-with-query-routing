import { useState, useCallback, useEffect } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, Trash2, FileText, Loader2, Link } from "lucide-react";
import { ingestFile, ingestUrl, getDocuments, deleteDocument, type Document } from "../api/client";

export function DocumentPanel() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [uploading, setUploading] = useState(false);
  const [urlInput, setUrlInput] = useState("");
  const [urlLoading, setUrlLoading] = useState(false);
  const [message, setMessage] = useState<{ text: string; type: "success" | "error" } | null>(null);

  const loadDocuments = async () => {
    try {
      const docs = await getDocuments();
      setDocuments(docs);
    } catch {
      // backend might not be running yet
    }
  };

  useEffect(() => { loadDocuments(); }, []);

  const showMsg = (text: string, type: "success" | "error") => {
    setMessage({ text, type });
    setTimeout(() => setMessage(null), 4000);
  };

  const onDrop = useCallback(async (accepted: File[]) => {
    setUploading(true);
    for (const file of accepted) {
      try {
        const result = await ingestFile(file);
        showMsg(`Ingested "${result.source}" — ${result.chunks_stored} chunks`, "success");
      } catch {
        showMsg(`Failed to ingest "${file.name}"`, "error");
      }
    }
    setUploading(false);
    loadDocuments();
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"], "text/plain": [".txt"], "text/markdown": [".md"] },
    disabled: uploading,
  });

  const handleIngestUrl = async () => {
    if (!urlInput.trim()) return;
    setUrlLoading(true);
    try {
      const result = await ingestUrl(urlInput.trim());
      showMsg(`Ingested "${result.source}" — ${result.chunks_stored} chunks`, "success");
      setUrlInput("");
      loadDocuments();
    } catch {
      showMsg("Failed to ingest URL", "error");
    } finally {
      setUrlLoading(false);
    }
  };

  const handleDelete = async (source: string) => {
    try {
      await deleteDocument(source);
      showMsg(`Deleted "${source}"`, "success");
      loadDocuments();
    } catch {
      showMsg("Failed to delete document", "error");
    }
  };

  return (
    <div className="p-4 space-y-4 h-full overflow-y-auto scrollbar-thin">
      <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider">Document Manager</h2>

      {message && (
        <div className={`text-sm px-3 py-2 rounded-lg ${
          message.type === "success" ? "bg-green-500/10 text-green-400 border border-green-500/20" : "bg-red-500/10 text-red-400 border border-red-500/20"
        }`}>
          {message.text}
        </div>
      )}

      {/* Drop zone */}
      <div {...getRootProps()} className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors ${
        isDragActive ? "border-blue-500/70 bg-blue-500/5" : "border-slate-700 hover:border-slate-600"
      } ${uploading ? "opacity-50 cursor-not-allowed" : ""}`}>
        <input {...getInputProps()} />
        {uploading ? (
          <div className="flex items-center justify-center gap-2 text-slate-400">
            <Loader2 className="w-5 h-5 animate-spin" />
            <span className="text-sm">Ingesting...</span>
          </div>
        ) : (
          <div className="space-y-2">
            <Upload className="w-8 h-8 text-slate-500 mx-auto" />
            <p className="text-sm text-slate-400">Drop PDFs, .txt, or .md files here</p>
            <p className="text-xs text-slate-600">or click to browse</p>
          </div>
        )}
      </div>

      {/* URL ingestion */}
      <div className="flex gap-2">
        <div className="flex-1 flex items-center gap-2 bg-slate-800 border border-slate-700 rounded-xl px-3 py-2">
          <Link className="w-4 h-4 text-slate-500 shrink-0" />
          <input
            type="text"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleIngestUrl()}
            placeholder="Ingest from URL..."
            className="flex-1 bg-transparent text-sm text-slate-200 placeholder-slate-500 focus:outline-none"
          />
        </div>
        <button
          onClick={handleIngestUrl}
          disabled={urlLoading || !urlInput.trim()}
          className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 px-3 py-2 rounded-xl transition-colors text-sm font-medium"
        >
          {urlLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Add"}
        </button>
      </div>

      {/* Document list */}
      <div className="space-y-2">
        <h3 className="text-xs font-medium text-slate-500 uppercase tracking-wider">
          Indexed Documents ({documents.length})
        </h3>
        {documents.length === 0 ? (
          <p className="text-sm text-slate-600 py-4 text-center">No documents indexed yet</p>
        ) : (
          documents.map((doc) => (
            <div key={doc.source} className="flex items-center gap-3 bg-slate-800 rounded-xl px-4 py-3 group">
              <FileText className="w-4 h-4 text-blue-400 shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm text-slate-200 truncate">{doc.source}</p>
                <p className="text-xs text-slate-500">{doc.chunk_count} chunks</p>
              </div>
              <button
                onClick={() => handleDelete(doc.source)}
                className="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-red-400 transition-all p-1 rounded"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
