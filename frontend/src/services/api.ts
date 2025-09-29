import axios from 'axios';
import { PricingResultRow, UploadResponse, UploadStatusResponse, CompetitorSummary } from '../types/pricing';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
});

api.interceptors.request.use(config => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const uploadFile = async (file: File): Promise<UploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post<UploadResponse>('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  });

  return response.data;
};

export const getUploadStatus = async (uploadId: string): Promise<UploadStatusResponse> => {
  const response = await api.get<UploadStatusResponse>(`/upload/${uploadId}/status`);
  return response.data;
};

export const getUploadResults = async (uploadId: string): Promise<PricingResultRow[]> => {
  const response = await api.get<PricingResultRow[]>(`/upload/${uploadId}/results`);
  return response.data;
};

export const exportResults = async (uploadId: string, format: 'csv' | 'excel') => {
  const response = await api.get(`/export/${format}`, {
    params: { upload_id: uploadId },
    responseType: 'blob'
  });
  const url = window.URL.createObjectURL(new Blob([response.data]));
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', `export_${uploadId}.${format}`);
  document.body.appendChild(link);
  link.click();
  link.remove();
};

export const requestPricingCalculation = async (payload: { upload_id: string }) => {
  await api.post('/pricing/run', payload);
};

export const fetchCompetitorSummary = async (ean: string): Promise<CompetitorSummary> => {
  const response = await api.get<CompetitorSummary>(`/competitors/${ean}`);
  return response.data;
};
