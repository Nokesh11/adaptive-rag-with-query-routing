import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_URL}/api`,
  timeout: 60000,
});

export interface Source {
  source: string;
  title: string;
  source_type: string;
  page: number | null;
}

export interface RouteLogEntry {
  step: string;
  route?: string;
  confidence?: number;
  reasoning?: string;
  is_faithful?: boolean;
  reason?: string;
  refined_query?: string;
  retry?: number;
}

export interface ChatResponse {
  answer: string;
  route: string;
  confidence: number;
  sources: Source[];
  route_log: RouteLogEntry[];
  conversation_id: string;
  retries: number;
}

export interface Document {
  source: string;
  chunk_count: number;
}

export const chatQuery = async (
  query: string,
  conversation_id?: string
): Promise<ChatResponse> => {
  const { data } = await api.post<ChatResponse>("/chat", { query, conversation_id });
  return data;
};

export const ingestUrl = async (url: string) => {
  const { data } = await api.post("/ingest/url", { url });
  return data;
};

export const ingestFile = async (file: File) => {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post("/ingest/file", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
};

export const getDocuments = async (): Promise<Document[]> => {
  const { data } = await api.get<Document[]>("/documents");
  return data;
};

export const deleteDocument = async (source: string) => {
  await api.delete("/documents", { data: { source } });
};

export const getRouteLogs = async () => {
  const { data } = await api.get("/route-logs");
  return data;
};
