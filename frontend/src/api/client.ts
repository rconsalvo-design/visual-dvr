import axios from 'axios';
import type { Canvas, AssetType, SmartAsset, CalibrationData, ProximityCheckResponse, AssetFullDetails, AssetRisksUpdateRequest } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Canvas API
export const canvasApi = {
  list: async (): Promise<Canvas[]> => {
    const response = await api.get('/canvases');
    return response.data;
  },

  get: async (id: string): Promise<Canvas> => {
    const response = await api.get(`/canvases/${id}`);
    return response.data;
  },

  create: async (name: string, description: string | null, image: File, page: number = 0, dpi: number = 200): Promise<Canvas> => {
    const formData = new FormData();
    formData.append('name', name);
    if (description) formData.append('description', description);
    formData.append('image', image);
    formData.append('page', page.toString());
    formData.append('dpi', dpi.toString());

    const response = await api.post('/canvases', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  calibrate: async (id: string, data: CalibrationData): Promise<Canvas> => {
    const response = await api.post(`/canvases/${id}/calibrate`, data);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/canvases/${id}`);
  },
};

// Asset Type API
export const assetTypeApi = {
  list: async (): Promise<AssetType[]> => {
    const response = await api.get('/asset-types');
    return response.data;
  },
};

// Smart Asset API
export const assetApi = {
  create: async (data: {
    canvas_id: string;
    asset_type_id: string;
    pos_x: number;
    pos_y: number;
  }): Promise<SmartAsset> => {
    const response = await api.post('/assets', data);
    return response.data;
  },

  update: async (id: string, data: Partial<SmartAsset>): Promise<SmartAsset> => {
    const response = await api.put(`/assets/${id}`, data);
    return response.data;
  },

  move: async (id: string, pos_x: number, pos_y: number): Promise<SmartAsset> => {
    const response = await api.post(`/assets/${id}/move`, null, {
      params: { pos_x, pos_y },
    });
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/assets/${id}`);
  },

  // Get full details including risks from Knowledge Graph
  getFullDetails: async (id: string): Promise<AssetFullDetails> => {
    const response = await api.get(`/assets/${id}/full-details`);
    return response.data;
  },

  // Update risk configuration for an asset
  updateRisks: async (id: string, data: AssetRisksUpdateRequest): Promise<AssetFullDetails> => {
    const response = await api.put(`/assets/${id}/risks`, data);
    return response.data;
  },
};

// Interference API
export const interferenceApi = {
  checkProximity: async (canvasId: string): Promise<ProximityCheckResponse> => {
    const response = await api.get(`/canvases/${canvasId}/check-proximity`);
    return response.data;
  },
};

// DVR Document API
export const dvrApi = {
  downloadPdf: async (canvasId: string): Promise<void> => {
    const response = await api.get(`/canvases/${canvasId}/dvr/pdf`, {
      responseType: 'blob',
    });

    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `DVR_${canvasId}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  downloadDocx: async (canvasId: string): Promise<void> => {
    const response = await api.get(`/canvases/${canvasId}/dvr/docx`, {
      responseType: 'blob',
    });

    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `DVR_${canvasId}.docx`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },

  previewData: async (canvasId: string): Promise<unknown> => {
    const response = await api.get(`/canvases/${canvasId}/dvr/preview`);
    return response.data;
  },
};

// Helper to get full image URL
export const getImageUrl = (path: string): string => {
  return `${API_BASE}${path}`;
};

export default api;
