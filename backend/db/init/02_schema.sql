-- Visual DVR Database Schema
-- Using PostGIS for spatial operations

-- CANVAS: The floor plan container
CREATE TABLE IF NOT EXISTS canvases (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    image_path VARCHAR(500) NOT NULL,

    -- Calibration data (pixels to meters)
    scale_px_per_meter FLOAT,  -- How many pixels = 1 meter
    calibration_point_1_x FLOAT,
    calibration_point_1_y FLOAT,
    calibration_point_2_x FLOAT,
    calibration_point_2_y FLOAT,
    calibration_distance_meters FLOAT,

    -- Image dimensions
    image_width INT,
    image_height INT,

    -- Metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- ASSET TYPES: Categories of smart assets (Extinguisher, Forklift, Worker, etc.)
CREATE TABLE IF NOT EXISTS asset_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE,
    icon_name VARCHAR(100) NOT NULL,  -- Icon identifier for frontend
    color VARCHAR(7) DEFAULT '#3B82F6',  -- Hex color

    -- Influence radius in METERS (will be converted using canvas scale)
    default_influence_radius_meters FLOAT DEFAULT 0,

    -- Risk categories this asset can generate
    risk_categories TEXT[],  -- e.g., ['noise', 'fire', 'mechanical']

    -- DVR document template fields
    dvr_template_fields JSONB,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- SMART ASSETS: Individual assets placed on canvases
CREATE TABLE IF NOT EXISTS smart_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canvas_id UUID NOT NULL REFERENCES canvases(id) ON DELETE CASCADE,
    asset_type_id UUID NOT NULL REFERENCES asset_types(id),

    -- Position stored as PostGIS geometry (in pixel coordinates)
    position GEOMETRY(POINT, 0),  -- SRID 0 for non-geographic coordinates

    -- Also store raw coordinates for easy access
    pos_x FLOAT NOT NULL,
    pos_y FLOAT NOT NULL,

    -- Custom influence radius (overrides default if set)
    custom_influence_radius_meters FLOAT,

    -- Asset-specific data (serial number, brand, etc.)
    metadata JSONB DEFAULT '{}',

    -- Linked documents (manuals, certificates)
    documents JSONB DEFAULT '[]',

    -- Status
    is_active BOOLEAN DEFAULT TRUE,

    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create spatial index for fast proximity queries
CREATE INDEX IF NOT EXISTS idx_smart_assets_position ON smart_assets USING GIST(position);
CREATE INDEX IF NOT EXISTS idx_smart_assets_canvas ON smart_assets(canvas_id);

-- INTERFERENCE LOGS: Record of detected risk situations
CREATE TABLE IF NOT EXISTS interference_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    canvas_id UUID NOT NULL REFERENCES canvases(id) ON DELETE CASCADE,

    -- The two assets involved
    source_asset_id UUID NOT NULL REFERENCES smart_assets(id) ON DELETE CASCADE,
    affected_asset_id UUID NOT NULL REFERENCES smart_assets(id) ON DELETE CASCADE,

    -- Risk details
    risk_type VARCHAR(100) NOT NULL,
    risk_level VARCHAR(20) DEFAULT 'medium',  -- low, medium, high, critical
    distance_meters FLOAT,

    -- DVR inclusion
    include_in_dvr BOOLEAN DEFAULT TRUE,
    dvr_description TEXT,

    -- Timestamps
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    resolved_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX IF NOT EXISTS idx_interference_canvas ON interference_logs(canvas_id);

-- Insert default asset types for MVP
INSERT INTO asset_types (name, icon_name, color, default_influence_radius_meters, risk_categories) VALUES
    ('Estintore', 'fire-extinguisher', '#EF4444', 0, ARRAY['fire_protection']),
    ('Lavoratore', 'user', '#3B82F6', 0.5, ARRAY['human']),
    ('Muletto', 'forklift', '#F59E0B', 3, ARRAY['mechanical', 'collision']),
    ('Macchina Rumorosa', 'volume-high', '#8B5CF6', 5, ARRAY['noise']),
    ('Zona Chimica', 'flask', '#10B981', 2, ARRAY['chemical']),
    ('Uscita Emergenza', 'door-open', '#22C55E', 0, ARRAY['evacuation']),
    ('Quadro Elettrico', 'bolt', '#EAB308', 1.5, ARRAY['electrical'])
ON CONFLICT (name) DO NOTHING;

-- Function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers for updated_at
CREATE TRIGGER update_canvases_updated_at
    BEFORE UPDATE ON canvases
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_smart_assets_updated_at
    BEFORE UPDATE ON smart_assets
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
