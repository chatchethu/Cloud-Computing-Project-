// Server / infrastructure types

export type CloudProvider = 'AWS' | 'Azure' | 'GCP' | 'Private';

export interface Server {
  id: string;
  name: string;
  description?: string;
  provider: CloudProvider;
  region: string;
  instance_type?: string;
  is_active: boolean;
  cpu_capacity: number;
  ram_capacity: number;
  storage_capacity: number;
  network_capacity: number;
  cpu_utilization: number;
  ram_utilization: number;
  idle_power: number;
  max_power: number;
  pue: number;
  cost_per_hour: number;
  electricity_price: number;
  created_at: string;
  updated_at: string;
}

export interface ServerListResponse {
  total: number;
  items: Server[];
}

// Carbon intensity data
export interface CarbonIntensityRecord {
  region: string;
  carbon_intensity_gco2_kwh: number;
}
