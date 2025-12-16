import { useEffect, useState, useCallback } from 'react';
import { MapContainer, ImageOverlay, useMapEvents, Circle, Polyline, useMap } from 'react-leaflet';
import L from 'leaflet';
import { useMapStore } from '../../store/mapStore';
import { getImageUrl } from '../../api/client';
import { AssetMarker } from './AssetMarker';
import { Crosshair } from './Crosshair';
import type { SmartAsset } from '../../types';

// Custom hook to handle map clicks for calibration and measurement
function ClickHandler() {
  const { calibrationMode, setCalibrationPoint, measureMode, setMeasurePoint } = useMapStore();

  useMapEvents({
    click(e) {
      const coords = { x: e.latlng.lng, y: -e.latlng.lat };

      // Handle calibration clicks
      if (calibrationMode === 'point1') {
        setCalibrationPoint('point1', coords);
      } else if (calibrationMode === 'point2') {
        setCalibrationPoint('point2', coords);
      }
      // Handle measurement clicks
      else if (measureMode === 'point1') {
        setMeasurePoint('point1', coords);
      } else if (measureMode === 'point2') {
        setMeasurePoint('point2', coords);
      }
    },
  });

  return null;
}

// Handler for dropping assets from sidebar
function DropHandler({ onDrop }: { onDrop: (x: number, y: number) => void }) {
  const map = useMap();

  useEffect(() => {
    const container = map.getContainer();
    if (!container) return;

    const handleDragOver = (e: DragEvent) => {
      e.preventDefault();
      if (e.dataTransfer) {
        e.dataTransfer.dropEffect = 'copy';
      }
    };

    const handleDrop = (e: DragEvent) => {
      e.preventDefault();
      const assetTypeId = e.dataTransfer?.getData('assetTypeId');
      if (!assetTypeId) return;

      const rect = container.getBoundingClientRect();
      const point = map.containerPointToLatLng([
        e.clientX - rect.left,
        e.clientY - rect.top,
      ]);

      // Store asset type ID for the parent to use
      (window as unknown as { __dropAssetTypeId: string }).__dropAssetTypeId = assetTypeId;
      onDrop(point.lng, -point.lat);
    };

    container.addEventListener('dragover', handleDragOver);
    container.addEventListener('drop', handleDrop);

    return () => {
      container.removeEventListener('dragover', handleDragOver);
      container.removeEventListener('drop', handleDrop);
    };
  }, [map, onDrop]);

  return null;
}

interface FloorPlanMapProps {
  className?: string;
}

export function FloorPlanMap({ className }: FloorPlanMapProps) {
  const { canvas, calibrationMode, calibrationPoints, addAsset, moveAsset, selectAsset, selectedAsset, alerts, showInfluenceRadius, measureMode, measurePoints, highlightedAssetTypeId, openInspector } = useMapStore();
  const [bounds, setBounds] = useState<L.LatLngBoundsExpression | null>(null);

  // Calculate bounds from image dimensions
  useEffect(() => {
    if (canvas?.image_width && canvas?.image_height) {
      // Use a coordinate system where Y increases downward (like image coords)
      // We'll negate Y in the overlay and markers
      const newBounds: L.LatLngBoundsExpression = [
        [0, 0],
        [-canvas.image_height, canvas.image_width],
      ];
      setBounds(newBounds);
    }
  }, [canvas?.image_width, canvas?.image_height]);

  const handleDrop = useCallback(
    (x: number, y: number) => {
      const assetTypeId = (window as unknown as { __dropAssetTypeId?: string }).__dropAssetTypeId;
      if (assetTypeId) {
        addAsset(assetTypeId, x, y);
        delete (window as unknown as { __dropAssetTypeId?: string }).__dropAssetTypeId;
      }
    },
    [addAsset]
  );

  const handleAssetDragEnd = useCallback(
    (asset: SmartAsset, newX: number, newY: number) => {
      moveAsset(asset.id, newX, newY);
    },
    [moveAsset]
  );

  if (!canvas || !bounds) {
    return (
      <div className={`flex items-center justify-center bg-gray-100 ${className}`}>
        <p className="text-gray-500">No floor plan loaded</p>
      </div>
    );
  }

  const imageUrl = getImageUrl(canvas.image_path);

  // Determine cursor mode class
  const cursorClass = calibrationMode !== 'none'
    ? 'calibration-mode'
    : measureMode !== 'none'
      ? 'measure-mode'
      : '';

  // Get influence radius in pixels for an asset
  const getInfluenceRadiusPixels = (asset: SmartAsset): number => {
    if (!canvas.scale_px_per_meter) return 0;
    const radiusMeters = asset.custom_influence_radius_meters ?? asset.asset_type?.default_influence_radius_meters ?? 0;
    return radiusMeters * canvas.scale_px_per_meter;
  };

  // Check if asset has alerts
  const getAssetAlertLevel = (assetId: string): string | null => {
    const alert = alerts.find(
      (a) => a.source_asset_id === assetId || a.affected_asset_id === assetId
    );
    return alert?.risk_level || null;
  };

  return (
    <MapContainer
      bounds={bounds}
      className={`${className} z-0 ${cursorClass}`}
      crs={L.CRS.Simple}
      minZoom={-2}
      maxZoom={4}
      zoomControl={true}
      attributionControl={false}
    >
      <ImageOverlay url={imageUrl} bounds={bounds} />

      <ClickHandler />
      <DropHandler onDrop={handleDrop} />

      {/* Render calibration line if in calibration mode */}
      {calibrationPoints.point1 && calibrationPoints.point2 && (
        <Polyline
          positions={[
            [-calibrationPoints.point1.y, calibrationPoints.point1.x],
            [-calibrationPoints.point2.y, calibrationPoints.point2.x],
          ]}
          pathOptions={{ color: '#ef4444', weight: 3, dashArray: '10, 5' }}
        />
      )}

      {/* Render calibration points - small crosshair markers */}
      {calibrationPoints.point1 && (
        <>
          <Circle
            center={[-calibrationPoints.point1.y, calibrationPoints.point1.x]}
            radius={3}
            pathOptions={{ color: '#ef4444', fillColor: '#ef4444', fillOpacity: 1, weight: 2 }}
          />
          <Polyline
            positions={[
              [-calibrationPoints.point1.y - 12, calibrationPoints.point1.x],
              [-calibrationPoints.point1.y + 12, calibrationPoints.point1.x],
            ]}
            pathOptions={{ color: '#ef4444', weight: 1.5 }}
          />
          <Polyline
            positions={[
              [-calibrationPoints.point1.y, calibrationPoints.point1.x - 12],
              [-calibrationPoints.point1.y, calibrationPoints.point1.x + 12],
            ]}
            pathOptions={{ color: '#ef4444', weight: 1.5 }}
          />
        </>
      )}
      {calibrationPoints.point2 && (
        <>
          <Circle
            center={[-calibrationPoints.point2.y, calibrationPoints.point2.x]}
            radius={3}
            pathOptions={{ color: '#ef4444', fillColor: '#ef4444', fillOpacity: 1, weight: 2 }}
          />
          <Polyline
            positions={[
              [-calibrationPoints.point2.y - 12, calibrationPoints.point2.x],
              [-calibrationPoints.point2.y + 12, calibrationPoints.point2.x],
            ]}
            pathOptions={{ color: '#ef4444', weight: 1.5 }}
          />
          <Polyline
            positions={[
              [-calibrationPoints.point2.y, calibrationPoints.point2.x - 12],
              [-calibrationPoints.point2.y, calibrationPoints.point2.x + 12],
            ]}
            pathOptions={{ color: '#ef4444', weight: 1.5 }}
          />
        </>
      )}

      {/* Render measurement line */}
      {measurePoints.point1 && measurePoints.point2 && (
        <Polyline
          positions={[
            [-measurePoints.point1.y, measurePoints.point1.x],
            [-measurePoints.point2.y, measurePoints.point2.x],
          ]}
          pathOptions={{ color: '#6366f1', weight: 3, dashArray: '10, 5' }}
        />
      )}

      {/* Render measurement points - small crosshair markers */}
      {measurePoints.point1 && (
        <>
          <Circle
            center={[-measurePoints.point1.y, measurePoints.point1.x]}
            radius={3}
            pathOptions={{ color: '#6366f1', fillColor: '#6366f1', fillOpacity: 1, weight: 2 }}
          />
          <Polyline
            positions={[
              [-measurePoints.point1.y - 12, measurePoints.point1.x],
              [-measurePoints.point1.y + 12, measurePoints.point1.x],
            ]}
            pathOptions={{ color: '#6366f1', weight: 1.5 }}
          />
          <Polyline
            positions={[
              [-measurePoints.point1.y, measurePoints.point1.x - 12],
              [-measurePoints.point1.y, measurePoints.point1.x + 12],
            ]}
            pathOptions={{ color: '#6366f1', weight: 1.5 }}
          />
        </>
      )}
      {measurePoints.point2 && (
        <>
          <Circle
            center={[-measurePoints.point2.y, measurePoints.point2.x]}
            radius={3}
            pathOptions={{ color: '#6366f1', fillColor: '#6366f1', fillOpacity: 1, weight: 2 }}
          />
          <Polyline
            positions={[
              [-measurePoints.point2.y - 12, measurePoints.point2.x],
              [-measurePoints.point2.y + 12, measurePoints.point2.x],
            ]}
            pathOptions={{ color: '#6366f1', weight: 1.5 }}
          />
          <Polyline
            positions={[
              [-measurePoints.point2.y, measurePoints.point2.x - 12],
              [-measurePoints.point2.y, measurePoints.point2.x + 12],
            ]}
            pathOptions={{ color: '#6366f1', weight: 1.5 }}
          />
        </>
      )}

      {/* Render asset influence radius circles */}
      {showInfluenceRadius && canvas.assets.map((asset) => {
        const radius = getInfluenceRadiusPixels(asset);
        if (radius <= 0) return null;

        const alertLevel = getAssetAlertLevel(asset.id);
        const circleColor = alertLevel === 'critical' ? '#dc2626' :
                           alertLevel === 'high' ? '#ea580c' :
                           alertLevel === 'medium' ? '#ca8a04' :
                           asset.asset_type?.color || '#3b82f6';

        return (
          <Circle
            key={`radius-${asset.id}`}
            center={[-asset.pos_y, asset.pos_x]}
            radius={radius}
            pathOptions={{
              color: circleColor,
              fillColor: circleColor,
              fillOpacity: alertLevel ? 0.25 : 0.1,
              weight: 2,
              dashArray: alertLevel ? undefined : '5, 5',
            }}
          />
        );
      })}

      {/* Render asset markers */}
      {canvas.assets.map((asset) => (
        <AssetMarker
          key={asset.id}
          asset={asset}
          isSelected={selectedAsset?.id === asset.id}
          isHighlighted={highlightedAssetTypeId === asset.asset_type_id}
          alertLevel={getAssetAlertLevel(asset.id)}
          onClick={() => {
            selectAsset(asset);
            openInspector(asset.id);
          }}
          onDragEnd={(newX, newY) => handleAssetDragEnd(asset, newX, newY)}
          disabled={calibrationMode !== 'none' || measureMode !== 'none'}
        />
      ))}

      {/* AutoCAD-style crosshair cursor */}
      <Crosshair
        active={calibrationMode !== 'none' || (measureMode !== 'none' && measureMode !== 'done')}
        color={calibrationMode !== 'none' ? '#ef4444' : '#6366f1'}
      />
    </MapContainer>
  );
}
