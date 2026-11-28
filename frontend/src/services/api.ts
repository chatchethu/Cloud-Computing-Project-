/**
 * API Service Layer
 * Centralized HTTP client for all backend API calls.
 * Uses fetch with base URL from environment variables.
 */

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
const API_BASE = `${BASE_URL}/api/v1`;

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

// ─── Workloads ────────────────────────────────────────────────────────────────
import type { Workload, WorkloadCreate, WorkloadListResponse } from '@/types/workload';
import type { Server, ServerListResponse, CarbonIntensityRecord } from '@/types/server';
import type {
  OptimizationRequest,
  OptimizationResponse,
  OptimizationRun,
} from '@/types/optimization';

export const workloadsApi = {
  list: (params?: { status?: string; sla_level?: string }) => {
    const q = new URLSearchParams(params as Record<string, string>).toString();
    return request<WorkloadListResponse>(`/workloads/${q ? `?${q}` : ''}`);
  },
  get: (id: string) => request<Workload>(`/workloads/${id}`),
  create: (data: WorkloadCreate) =>
    request<Workload>('/workloads/', { method: 'POST', body: JSON.stringify(data) }),
  cancel: (id: string) =>
    request<void>(`/workloads/${id}`, { method: 'DELETE' }),
};

// ─── Servers ──────────────────────────────────────────────────────────────────
export const serversApi = {
  list: (params?: { provider?: string; region?: string }) => {
    const q = new URLSearchParams(params as Record<string, string>).toString();
    return request<ServerListResponse>(`/servers/${q ? `?${q}` : ''}`);
  },
  get: (id: string) => request<Server>(`/servers/${id}`),
  register: (data: Omit<Server, 'id' | 'created_at' | 'updated_at' | 'is_active' | 'cpu_utilization' | 'ram_utilization'>) =>
    request<Server>('/servers/', { method: 'POST', body: JSON.stringify(data) }),
};

// ─── Optimization ─────────────────────────────────────────────────────────────
export const optimizationApi = {
  run: (data: OptimizationRequest) =>
    request<OptimizationResponse>('/optimize/run', { method: 'POST', body: JSON.stringify(data) }),
  listRuns: () => request<OptimizationRun[]>('/optimize/runs'),
  getRun: (id: string) => request<OptimizationRun>(`/optimize/runs/${id}`),
};

// ─── Carbon ───────────────────────────────────────────────────────────────────
export const carbonApi = {
  getAllIntensities: () => request<CarbonIntensityRecord[]>('/carbon/intensity'),
  getRegionIntensity: (region: string) =>
    request<CarbonIntensityRecord>(`/carbon/intensity/${region}`),
  rankRegions: (regions: string[]) =>
    request<CarbonIntensityRecord[]>(`/carbon/rank?regions=${regions.join(',')}`),
};
