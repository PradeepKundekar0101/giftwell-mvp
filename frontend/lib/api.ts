import type {
  Product,
  RecommendationRequest,
  RecommendationResponse,
  SavedProduct,
  SearchDetail,
  SearchSummary,
  User,
} from "./types";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

const TOKEN_KEY = "giftwell_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem(TOKEN_KEY, token);
  else window.localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  code: string;
  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function request<T>(
  path: string,
  options: { method?: string; body?: unknown; auth?: boolean } = {},
): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (options.auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    method: options.method ?? "GET",
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });

  if (res.status === 204) return undefined as T;

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const err = data?.error;
    throw new ApiError(
      res.status,
      err?.code ?? "error",
      err?.message ?? res.statusText,
    );
  }
  return data as T;
}

export const api = {
  // Auth
  signup: (email: string, password: string, name: string) =>
    request<{ access_token: string }>("/auth/signup", {
      method: "POST",
      body: { email, password, name },
    }),
  login: (email: string, password: string) =>
    request<{ access_token: string }>("/auth/login", {
      method: "POST",
      body: { email, password },
    }),
  me: () => request<User>("/auth/me", { auth: true }),

  // Recommendations
  recommend: (body: Partial<RecommendationRequest>) =>
    request<RecommendationResponse>("/recommendations", {
      method: "POST",
      body,
      auth: true,
    }),

  // Catalog
  listProducts: (params: Record<string, string | number> = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).map(([k, v]) => [k, String(v)]),
    ).toString();
    return request<{ items: Product[]; limit: number; offset: number }>(
      `/products${qs ? `?${qs}` : ""}`,
    );
  },

  // Saved
  listSaved: () => request<SavedProduct[]>("/me/saved", { auth: true }),
  save: (productId: string) =>
    request<SavedProduct>("/me/saved", {
      method: "POST",
      body: { product_id: productId },
      auth: true,
    }),
  unsave: (productId: string) =>
    request<void>(`/me/saved/${productId}`, { method: "DELETE", auth: true }),

  // History
  listSearches: () => request<SearchSummary[]>("/me/searches", { auth: true }),
  getSearch: (id: string) =>
    request<SearchDetail>(`/me/searches/${id}`, { auth: true }),

  // Admin
  createProduct: (body: Partial<Product>) =>
    request<Product>("/admin/products", { method: "POST", body, auth: true }),
  updateProduct: (id: string, body: Partial<Product>) =>
    request<Product>(`/admin/products/${id}`, {
      method: "PATCH",
      body,
      auth: true,
    }),
  deleteProduct: (id: string) =>
    request<void>(`/admin/products/${id}`, { method: "DELETE", auth: true }),
  importProducts: (products: Partial<Product>[]) =>
    request<{ created: number }>("/admin/products/import", {
      method: "POST",
      body: { products },
      auth: true,
    }),
};

export function formatPrice(cents: number | null, currency = "USD"): string {
  if (cents === null || cents === undefined) return "Price varies";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(cents / 100);
}
