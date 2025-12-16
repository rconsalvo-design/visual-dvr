import { useMemo, useRef, useEffect } from 'react';
import { Marker } from 'react-leaflet';
import L from 'leaflet';
import { renderToString } from 'react-dom/server';
import { AssetIcon } from '../icons/AssetIcons';
import type { SmartAsset } from '../../types';

interface AssetMarkerProps {
  asset: SmartAsset;
  isSelected: boolean;
  isHighlighted: boolean;
  alertLevel: string | null;
  onClick: () => void;
  onDragEnd: (newX: number, newY: number) => void;
  disabled?: boolean;
}

export function AssetMarker({
  asset,
  isSelected,
  isHighlighted,
  alertLevel,
  onClick,
  onDragEnd,
  disabled = false,
}: AssetMarkerProps) {
  const markerRef = useRef<L.Marker | null>(null);

  // Create custom icon
  const icon = useMemo(() => {
    const color = asset.asset_type?.color || '#3b82f6';
    const iconName = asset.asset_type?.icon_name || 'help-circle';
    const size = isHighlighted ? 50 : 40; // Larger when highlighted

    // Alert styling
    const borderColor = alertLevel === 'critical' ? '#dc2626' :
                       alertLevel === 'high' ? '#ea580c' :
                       alertLevel === 'medium' ? '#ca8a04' :
                       isSelected ? '#1d4ed8' : color;

    const pulseClass = alertLevel ? 'animate-pulse' : '';

    // Highlight effect: pulsing glow ring
    const highlightStyle = isHighlighted ? {
      animation: 'highlight-pulse 1s ease-in-out infinite',
      boxShadow: `0 0 0 4px ${color}80, 0 0 20px ${color}60, 0 4px 12px rgba(0, 0, 0, 0.3)`,
    } : {};

    const iconHtml = renderToString(
      <div
        style={{
          width: size,
          height: size,
          backgroundColor: isHighlighted ? `${color}15` : 'white',
          borderRadius: '50%',
          border: `${isHighlighted ? 4 : 3}px solid ${borderColor}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          boxShadow: isSelected
            ? '0 0 0 3px rgba(59, 130, 246, 0.5), 0 4px 12px rgba(0, 0, 0, 0.3)'
            : isHighlighted
              ? `0 0 0 4px ${color}50, 0 0 15px ${color}40, 0 4px 12px rgba(0, 0, 0, 0.3)`
              : '0 2px 8px rgba(0, 0, 0, 0.3)',
          cursor: disabled ? 'default' : 'grab',
          transform: isHighlighted ? 'scale(1.1)' : 'scale(1)',
          transition: 'all 0.2s ease',
          ...highlightStyle,
        }}
        className={pulseClass}
      >
        <AssetIcon iconName={iconName} size={isHighlighted ? 24 : 20} color={color} />
      </div>
    );

    return L.divIcon({
      html: iconHtml,
      className: `asset-marker-icon ${isHighlighted ? 'highlighted' : ''}`,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
    });
  }, [asset.asset_type, isSelected, isHighlighted, alertLevel, disabled]);

  // Handle drag end
  useEffect(() => {
    const marker = markerRef.current;
    if (!marker) return;

    const handleDragEnd = () => {
      const pos = marker.getLatLng();
      onDragEnd(pos.lng, -pos.lat);
    };

    marker.on('dragend', handleDragEnd);
    return () => {
      marker.off('dragend', handleDragEnd);
    };
  }, [onDragEnd]);

  return (
    <Marker
      ref={markerRef}
      position={[-asset.pos_y, asset.pos_x]}
      icon={icon}
      draggable={!disabled}
      eventHandlers={{
        click: onClick,
      }}
    />
  );
}
