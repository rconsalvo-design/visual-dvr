import { useEffect, useState } from 'react';
import { useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';

interface CrosshairProps {
  active: boolean;
  color?: string;
}

/**
 * AutoCAD-style crosshair that follows the mouse cursor
 * Shows perpendicular lines extending from cursor position
 */
export function Crosshair({ active, color = '#6366f1' }: CrosshairProps) {
  const map = useMap();
  const [position, setPosition] = useState<L.LatLng | null>(null);
  const [visible, setVisible] = useState(false);

  useMapEvents({
    mousemove(e) {
      if (active) {
        setPosition(e.latlng);
        setVisible(true);
      }
    },
    mouseout() {
      setVisible(false);
    },
  });

  useEffect(() => {
    if (!active) {
      setVisible(false);
      setPosition(null);
    }
  }, [active]);

  useEffect(() => {
    if (!active || !visible || !position) return;

    const container = map.getContainer();

    // Create SVG overlay for crosshair
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'crosshair-overlay');
    svg.style.cssText = `
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
      z-index: 1000;
    `;

    // Convert lat/lng to pixel position
    const point = map.latLngToContainerPoint(position);

    // Crosshair size
    const armLength = 20;
    const gapRadius = 6;
    const centerRadius = 2;

    // Create crosshair lines (with gap in center)
    svg.innerHTML = `
      <!-- Horizontal line left -->
      <line x1="${point.x - armLength}" y1="${point.y}" x2="${point.x - gapRadius}" y2="${point.y}"
            stroke="${color}" stroke-width="1.5" />
      <!-- Horizontal line right -->
      <line x1="${point.x + gapRadius}" y1="${point.y}" x2="${point.x + armLength}" y2="${point.y}"
            stroke="${color}" stroke-width="1.5" />
      <!-- Vertical line top -->
      <line x1="${point.x}" y1="${point.y - armLength}" x2="${point.x}" y2="${point.y - gapRadius}"
            stroke="${color}" stroke-width="1.5" />
      <!-- Vertical line bottom -->
      <line x1="${point.x}" y1="${point.y + gapRadius}" x2="${point.x}" y2="${point.y + armLength}"
            stroke="${color}" stroke-width="1.5" />
      <!-- Center dot -->
      <circle cx="${point.x}" cy="${point.y}" r="${centerRadius}"
              fill="${color}" />
    `;

    // Remove any existing crosshair
    const existing = container.querySelector('.crosshair-overlay');
    if (existing) {
      existing.remove();
    }

    container.appendChild(svg);

    return () => {
      svg.remove();
    };
  }, [map, position, visible, active, color]);

  return null;
}
