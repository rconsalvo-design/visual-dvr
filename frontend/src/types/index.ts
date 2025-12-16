export interface AssetType {
  id: string;
  name: string;
  icon_name: string;
  color: string;
  default_influence_radius_meters: number;
  risk_categories: string[] | null;
  created_at: string;
}

export interface SmartAsset {
  id: string;
  canvas_id: string;
  asset_type_id: string;
  pos_x: number;
  pos_y: number;
  custom_influence_radius_meters: number | null;
  metadata: Record<string, unknown>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  asset_type?: AssetType;
}

export interface Canvas {
  id: string;
  name: string;
  description: string | null;
  image_path: string;
  scale_px_per_meter: number | null;
  calibration_point_1_x: number | null;
  calibration_point_1_y: number | null;
  calibration_point_2_x: number | null;
  calibration_point_2_y: number | null;
  calibration_distance_meters: number | null;
  image_width: number | null;
  image_height: number | null;
  created_at: string;
  updated_at: string;
  assets: SmartAsset[];
}

export interface CalibrationData {
  point_1_x: number;
  point_1_y: number;
  point_2_x: number;
  point_2_y: number;
  distance_meters: number;
}

export interface ProximityAlert {
  source_asset_id: string;
  source_asset_name: string;
  affected_asset_id: string;
  affected_asset_name: string;
  risk_type: string;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  distance_meters: number;
  distance_pixels: number;
  message: string;
}

export interface ProximityCheckResponse {
  alerts: ProximityAlert[];
  total_alerts: number;
}

export type CalibrationMode = 'none' | 'point1' | 'point2' | 'distance';

export interface MapState {
  canvas: Canvas | null;
  assetTypes: AssetType[];
  selectedAsset: SmartAsset | null;
  calibrationMode: CalibrationMode;
  calibrationPoints: {
    point1: { x: number; y: number } | null;
    point2: { x: number; y: number } | null;
  };
  alerts: ProximityAlert[];
  isLoading: boolean;
}


// ============ Risk Management Types ============

export interface PreventionMeasure {
  code: string;
  description: string;
  measure_type: string;
  mandatory: boolean;
  implementation_details?: string;
  frequency?: string;
}

export interface AssetRiskConfig {
  is_active: boolean;
  severity_override?: number;
  probability_override?: number;
  notes?: string;
}

export interface AssetRiskItem {
  code: string;
  title: string;
  category: string;
  is_active: boolean;
  severity: number;
  probability: number;
  risk_level: 'low' | 'medium' | 'high' | 'critical';
  legal_reference?: string;
  measures: PreventionMeasure[];
  notes?: string;
}

export interface CustomRisk {
  id?: string;
  title: string;
  description: string;
  severity: number;
  probability: number;
  measures: string[];
}

export interface AssetFullDetails {
  id: string;
  canvas_id: string;
  asset_type_id: string;
  pos_x: number;
  pos_y: number;
  custom_influence_radius_meters: number | null;
  asset_metadata: Record<string, unknown>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  asset_type?: AssetType;
  custom_name?: string;
  display_name: string;
  template_risks: AssetRiskItem[];
  custom_risks: CustomRisk[];
  total_risks: number;
  active_risks_count: number;
  critical_risks_count: number;
  high_risks_count: number;
}

export interface AssetRisksUpdateRequest {
  active_risks: Record<string, AssetRiskConfig>;
  custom_risks: CustomRisk[];
  custom_name?: string;
  custom_influence_radius_meters?: number;
}
