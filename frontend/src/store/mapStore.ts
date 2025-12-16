import { create } from 'zustand';
import type { Canvas, AssetType, SmartAsset, ProximityAlert, CalibrationMode } from '../types';
import { canvasApi, assetTypeApi, assetApi, interferenceApi } from '../api/client';

type MeasureMode = 'none' | 'point1' | 'point2' | 'done';

interface MapStore {
  // State
  canvas: Canvas | null;
  assetTypes: AssetType[];
  selectedAsset: SmartAsset | null;
  inspectorAssetId: string | null;  // Asset being inspected in sidebar
  calibrationMode: CalibrationMode;
  calibrationPoints: {
    point1: { x: number; y: number } | null;
    point2: { x: number; y: number } | null;
  };
  alerts: ProximityAlert[];
  isLoading: boolean;
  error: string | null;

  // Measurement tool
  measureMode: MeasureMode;
  measurePoints: {
    point1: { x: number; y: number } | null;
    point2: { x: number; y: number } | null;
  };
  measuredDistance: number | null;

  // UI Settings
  showInfluenceRadius: boolean;
  showAlerts: boolean;
  highlightedAssetTypeId: string | null;

  // Actions
  loadCanvas: (id: string) => Promise<void>;
  loadAssetTypes: () => Promise<void>;
  createCanvas: (name: string, description: string | null, image: File, page?: number, dpi?: number) => Promise<Canvas>;
  addAsset: (assetTypeId: string, x: number, y: number) => Promise<void>;
  moveAsset: (assetId: string, x: number, y: number) => Promise<void>;
  updateAsset: (assetId: string, data: { custom_influence_radius_meters?: number | null; asset_metadata?: Record<string, unknown> }) => Promise<void>;
  selectAsset: (asset: SmartAsset | null) => void;
  openInspector: (assetId: string) => void;
  closeInspector: () => void;
  deleteSelectedAsset: () => Promise<void>;
  setCalibrationMode: (mode: CalibrationMode) => void;
  setCalibrationPoint: (point: 'point1' | 'point2', coords: { x: number; y: number }) => void;
  submitCalibration: (distanceMeters: number) => Promise<void>;
  checkProximity: () => Promise<void>;
  clearError: () => void;

  // UI Actions
  toggleInfluenceRadius: () => void;
  toggleAlerts: () => void;
  setHighlightedAssetType: (assetTypeId: string | null) => void;
  deleteAllAssets: () => Promise<void>;

  // Measurement Actions
  startMeasure: () => void;
  setMeasurePoint: (point: 'point1' | 'point2', coords: { x: number; y: number }) => void;
  clearMeasure: () => void;
}

export const useMapStore = create<MapStore>((set, get) => ({
  // Initial state
  canvas: null,
  assetTypes: [],
  selectedAsset: null,
  inspectorAssetId: null,
  calibrationMode: 'none',
  calibrationPoints: { point1: null, point2: null },
  alerts: [],
  isLoading: false,
  error: null,

  // UI Settings
  showInfluenceRadius: true,
  showAlerts: true,
  highlightedAssetTypeId: null,

  // Measurement tool
  measureMode: 'none',
  measurePoints: { point1: null, point2: null },
  measuredDistance: null,

  // Actions
  loadCanvas: async (id: string) => {
    set({ isLoading: true, error: null });
    try {
      const canvas = await canvasApi.get(id);
      set({ canvas, isLoading: false });

      // Check proximity after loading
      if (canvas.scale_px_per_meter) {
        get().checkProximity();
      }
    } catch (err) {
      set({ error: 'Failed to load canvas', isLoading: false });
    }
  },

  loadAssetTypes: async () => {
    try {
      const assetTypes = await assetTypeApi.list();
      set({ assetTypes });
    } catch (err) {
      set({ error: 'Failed to load asset types' });
    }
  },

  createCanvas: async (name: string, description: string | null, image: File, page: number = 0, dpi: number = 200) => {
    set({ isLoading: true, error: null });
    try {
      const canvas = await canvasApi.create(name, description, image, page, dpi);
      set({ canvas, isLoading: false });
      return canvas;
    } catch (err) {
      set({ error: 'Failed to create canvas', isLoading: false });
      throw err;
    }
  },

  addAsset: async (assetTypeId: string, x: number, y: number) => {
    const { canvas } = get();
    if (!canvas) return;

    try {
      const newAsset = await assetApi.create({
        canvas_id: canvas.id,
        asset_type_id: assetTypeId,
        pos_x: x,
        pos_y: y,
      });

      set((state) => ({
        canvas: state.canvas
          ? {
              ...state.canvas,
              assets: [...state.canvas.assets, newAsset],
            }
          : null,
      }));

      // Check proximity after adding
      if (canvas.scale_px_per_meter) {
        get().checkProximity();
      }
    } catch (err) {
      set({ error: 'Failed to add asset' });
    }
  },

  moveAsset: async (assetId: string, x: number, y: number) => {
    const { canvas } = get();
    if (!canvas) return;

    // Optimistic update
    set((state) => ({
      canvas: state.canvas
        ? {
            ...state.canvas,
            assets: state.canvas.assets.map((a) =>
              a.id === assetId ? { ...a, pos_x: x, pos_y: y } : a
            ),
          }
        : null,
    }));

    try {
      await assetApi.move(assetId, x, y);

      // Check proximity after moving
      if (canvas.scale_px_per_meter) {
        get().checkProximity();
      }
    } catch (err) {
      // Revert on error
      get().loadCanvas(canvas.id);
      set({ error: 'Failed to move asset' });
    }
  },

  selectAsset: (asset: SmartAsset | null) => {
    set({ selectedAsset: asset });
  },

  openInspector: (assetId: string) => {
    set({ inspectorAssetId: assetId });
  },

  closeInspector: () => {
    set({ inspectorAssetId: null });
  },

  deleteSelectedAsset: async () => {
    const { selectedAsset, canvas } = get();
    if (!selectedAsset || !canvas) return;

    try {
      await assetApi.delete(selectedAsset.id);
      set((state) => ({
        canvas: state.canvas
          ? {
              ...state.canvas,
              assets: state.canvas.assets.filter((a) => a.id !== selectedAsset.id),
            }
          : null,
        selectedAsset: null,
      }));

      // Recheck proximity
      get().checkProximity();
    } catch (err) {
      set({ error: 'Failed to delete asset' });
    }
  },

  setCalibrationMode: (mode: CalibrationMode) => {
    set({
      calibrationMode: mode,
      calibrationPoints: mode === 'none' ? { point1: null, point2: null } : get().calibrationPoints,
    });
  },

  setCalibrationPoint: (point: 'point1' | 'point2', coords: { x: number; y: number }) => {
    set((state) => ({
      calibrationPoints: {
        ...state.calibrationPoints,
        [point]: coords,
      },
      calibrationMode: point === 'point1' ? 'point2' : 'distance',
    }));
  },

  submitCalibration: async (distanceMeters: number) => {
    const { canvas, calibrationPoints } = get();
    if (!canvas || !calibrationPoints.point1 || !calibrationPoints.point2) return;

    try {
      const updatedCanvas = await canvasApi.calibrate(canvas.id, {
        point_1_x: calibrationPoints.point1.x,
        point_1_y: calibrationPoints.point1.y,
        point_2_x: calibrationPoints.point2.x,
        point_2_y: calibrationPoints.point2.y,
        distance_meters: distanceMeters,
      });

      set({
        canvas: { ...updatedCanvas, assets: canvas.assets },
        calibrationMode: 'none',
        calibrationPoints: { point1: null, point2: null },
      });

      // Now check proximity with the new scale
      get().checkProximity();
    } catch (err) {
      set({ error: 'Failed to calibrate canvas' });
    }
  },

  checkProximity: async () => {
    const { canvas } = get();
    if (!canvas || !canvas.scale_px_per_meter) return;

    try {
      const response = await interferenceApi.checkProximity(canvas.id);
      set({ alerts: response.alerts });
    } catch (err) {
      // Silently fail proximity check
      console.error('Proximity check failed:', err);
    }
  },

  clearError: () => set({ error: null }),

  // Update asset (custom radius, metadata)
  updateAsset: async (assetId: string, data: { custom_influence_radius_meters?: number | null; asset_metadata?: Record<string, unknown> }) => {
    const { canvas } = get();
    if (!canvas) return;

    try {
      const updatedAsset = await assetApi.update(assetId, data);

      set((state) => ({
        canvas: state.canvas
          ? {
              ...state.canvas,
              assets: state.canvas.assets.map((a) =>
                a.id === assetId ? updatedAsset : a
              ),
            }
          : null,
        selectedAsset: state.selectedAsset?.id === assetId ? updatedAsset : state.selectedAsset,
      }));

      // Recheck proximity after updating radius
      if (canvas.scale_px_per_meter) {
        get().checkProximity();
      }
    } catch (err) {
      set({ error: 'Failed to update asset' });
    }
  },

  // UI Actions
  toggleInfluenceRadius: () => {
    set((state) => ({ showInfluenceRadius: !state.showInfluenceRadius }));
  },

  toggleAlerts: () => {
    set((state) => ({ showAlerts: !state.showAlerts }));
  },

  setHighlightedAssetType: (assetTypeId: string | null) => {
    set({ highlightedAssetTypeId: assetTypeId });
  },

  deleteAllAssets: async () => {
    const { canvas } = get();
    if (!canvas || canvas.assets.length === 0) return;

    try {
      // Delete all assets one by one
      for (const asset of canvas.assets) {
        await assetApi.delete(asset.id);
      }

      set((state) => ({
        canvas: state.canvas
          ? { ...state.canvas, assets: [] }
          : null,
        selectedAsset: null,
        alerts: [],
      }));
    } catch (err) {
      set({ error: 'Failed to delete all assets' });
      // Reload canvas to sync state
      get().loadCanvas(canvas.id);
    }
  },

  // Measurement Actions
  startMeasure: () => {
    set({
      measureMode: 'point1',
      measurePoints: { point1: null, point2: null },
      measuredDistance: null,
    });
  },

  setMeasurePoint: (point: 'point1' | 'point2', coords: { x: number; y: number }) => {
    const { canvas, measurePoints } = get();

    if (point === 'point1') {
      set({
        measurePoints: { point1: coords, point2: null },
        measureMode: 'point2',
        measuredDistance: null,
      });
    } else {
      // Calculate distance when second point is set
      const point1 = measurePoints.point1;
      if (point1 && canvas?.scale_px_per_meter) {
        const pixelDistance = Math.sqrt(
          Math.pow(coords.x - point1.x, 2) + Math.pow(coords.y - point1.y, 2)
        );
        const metersDistance = pixelDistance / canvas.scale_px_per_meter;

        set({
          measurePoints: { ...measurePoints, point2: coords },
          measureMode: 'done',
          measuredDistance: metersDistance,
        });
      } else {
        set({
          measurePoints: { ...measurePoints, point2: coords },
          measureMode: 'done',
          measuredDistance: null,
        });
      }
    }
  },

  clearMeasure: () => {
    set({
      measureMode: 'none',
      measurePoints: { point1: null, point2: null },
      measuredDistance: null,
    });
  },
}));
