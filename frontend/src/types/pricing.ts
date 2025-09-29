export type PricingStatus = 'pending' | 'processing' | 'completed' | 'error';

export interface PricingResultRow {
  ean: string;
  brand: string;
  model: string;
  size: string;
  purchasePrice?: number | null;
  suggestedPrice?: number | null;
  margin?: number | null;
  marginPercent?: number | null;
  competitiveScore?: number;
  status: 'matched' | 'similar' | 'not_found' | 'error';
  reason?: string | null;
}

export interface UploadStatusResponse {
  upload_id: string;
  status: PricingStatus;
  processed_rows: number;
  total_rows: number;
  matched_rows: number;
  warnings?: string[];
  errors?: string[];
}

export interface UploadResponse {
  upload_id: string;
  status: PricingStatus;
  row_count?: number;
  warnings?: string[];
  errors?: string[];
}

export interface CompetitorSummary {
  offer_count: number;
  min_price: number;
  avg_price: number;
  max_price: number;
  price_difference?: number;
}

export interface TireDetails {
  ean: string;
  brand: string;
  model: string;
  size: string;
  productionYear?: number;
  quantity?: number;
  season?: 'summer' | 'winter' | 'all-season';
}
