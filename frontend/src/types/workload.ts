// Workload types matching backend schemas

export type SLALevel = 'Critical' | 'High' | 'Medium' | 'Low';
export type WorkloadType = 'Batch' | 'Interactive' | 'Streaming' | 'Stateful';
export type WorkloadStatus = 'Pending' | 'Queued' | 'Running' | 'Completed' | 'Failed' | 'Cancelled';

export interface Workload {
  id: string;
  name: string;
  description?: string;
  cpu_required: number;
  ram_required: number;
  storage_required: number;
  network_required: number;
  runtime_estimate: number;
  priority: number;
  sla_level: SLALevel;
  workload_type: WorkloadType;
  status: WorkloadStatus;
  deadline?: string;
  created_at: string;
  updated_at: string;
}

export interface WorkloadCreate {
  name: string;
  description?: string;
  cpu_required: number;
  ram_required: number;
  storage_required: number;
  network_required: number;
  runtime_estimate: number;
  priority: number;
  sla_level: SLALevel;
  workload_type: WorkloadType;
  deadline?: string;
}

export interface WorkloadListResponse {
  total: number;
  items: Workload[];
}
