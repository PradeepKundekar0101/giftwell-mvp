export interface Product {
  id: string;
  name: string;
  description: string;
  price_cents: number | null;
  currency: string;
  category: string;
  occasion_tags: string[];
  recipient_tags: string[];
  vibe_tags: string[];
  image_url: string | null;
  product_url: string | null;
  retailer: string | null;
  in_stock: boolean;
  source: string;
}

export interface RecommendationItem {
  rank: number;
  reason: string;
  product: Product;
}

export interface RecommendationRequest {
  recipient_details: string;
  occasion: string;
  relationship_type: string;
  budget_min_cents: number;
  budget_max_cents: number;
  vibes: string[];
  count: number;
  sources: string[];
}

export interface RecommendationResponse {
  search_id: string;
  request: RecommendationRequest;
  recommendations: RecommendationItem[];
  degraded: boolean;
}

export interface User {
  id: string;
  email: string;
  name: string;
  is_admin: boolean;
}

export interface SavedProduct {
  id: string;
  created_at: string;
  product: Product;
}

export interface SearchSummary {
  id: string;
  input: RecommendationRequest;
  created_at: string;
}

export interface SearchDetail extends SearchSummary {
  recommendations: RecommendationItem[];
}
