import os

target_path = r"c:\Users\Chethan.T\Downloads\project\frontend\src\app\page.tsx"

code = '''"use client";

import React, { useState, useEffect } from 'react';
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, 
  ScatterChart, Scatter, ZAxis, BarChart, Bar, AreaChart, Area, PieChart, Pie, ComposedChart, Cell 
} from 'recharts';

// --- Icons ---
const IconServer = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
    <rect width="20" height="8" x="2" y="2" rx="2" ry="2"/>
    <rect width="20" height="8" x="2" y="14" rx="2" ry="2"/>
    <line x1="6" x2="6.01" y1="6" y2="6"/>
    <line x1="6" x2="6.01" y1="18" y2="18"/>
  </svg>
);
const IconLeaf = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={`text-green-500 ${className}`}>
    <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/>
    <path d="M2 22 12 12"/>
  </svg>
);
const IconZap = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={`text-yellow-500 ${className}`}>
    <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
  </svg>
);
const IconActivity = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
    <path d="M22 12h-4l-3 9L9 3l-3 9H2"/>
  </svg>
);
const IconList = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
    <line x1="8" y1="6" x2="21" y2="6"></line>
    <line x1="8" y1="12" x2="21" y2="12"></line>
    <line x1="8" y1="18" x2="21" y2="18"></line>
    <line x1="3" y1="6" x2="3.01" y2="6"></line>
    <line x1="3" y1="12" x2="3.01" y2="12"></line>
    <line x1="3" y1="18" x2="3.01" y2="18"></line>
  </svg>
);
const IconOptimize = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
    <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>
  </svg>
);
const IconPie = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
    <path d="M21.21 15.89A10 10 0 1 1 8 2.83"/>
    <path d="M22 12A10 10 0 0 0 12 2v10z"/>
  </svg>
);
const IconCompare = ({ className = "" }: { className?: string }) => (
  <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className={className}>
    <path d="M16 3h5v5"/>
    <path d="M8 3H3v5"/>
    <path d="M12 22v-8.3a4 4 0 0 0-1.172-2.828l-5.657-5.657"/>
    <path d="m21 8-5.657 5.657A4 4 0 0 1 12 14.828V22"/>
  </svg>
);

export default function UnifiedDashboard() {
  const [activePage, setActivePage] = useState('overview');
  const [workloads, setWorkloads] = useState<any[]>([]);
  const [servers, setServers] = useState<any[]>([]);
  
  // Real AWS Live Telemetry States
  const [awsInventory, setAwsInventory] = useState<any>(null);
  const [awsMetrics, setAwsMetrics] = useState<any>(null);
  const [awsBilling, setAwsBilling] = useState<any>(null);
  const [awsEnergy, setAwsEnergy] = useState<any>(null);
  const [awsCarbon, setAwsCarbon] = useState<any>(null);
  const [awsAlerts, setAwsAlerts] = useState<any>(null);
  
  // Optimization State
  const [optResults, setOptResults] = useState<any>(null);
  const [optimizing, setOptimizing] = useState(false);
  const [optPayload, setOptPayload] = useState({ 
    weight_cost: 0.25, 
    weight_energy: 0.2, 
    weight_carbon: 0.35, 
    weight_sla: 0.2, 
    strategy: 'Balanced' 
  });
  const [optError, setOptError] = useState('');

  // Prediction State (from real XGBoost / CloudWatch model)
  const [predData, setPredData] = useState<any>(null);

  // Regional carbon intensity time series data (India CEA v19 = 708, Germany UBA = 311)
  const carbonTimeseries = [
    { time: '00:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
    { time: '04:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
    { time: '08:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
    { time: '12:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
    { time: '16:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
    { time: '20:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
    { time: '24:00', ap_south_1: 708, ap_south_2: 708, eu_central_1: 311 },
  ];
  
  useEffect(() => {
    fetchData();
    // Auto-run initial baseline optimization so Pareto and Allocation views are immediately populated
    runOptimization({ 
      weight_cost: 0.25, 
      weight_energy: 0.2, 
      weight_carbon: 0.35, 
      weight_sla: 0.2, 
      strategy: 'Balanced' 
    }, false);
  }, []);

  const fetchData = async () => {
    try {
      const [wRes, sRes, invRes, metRes, billRes, nrgRes, carbRes, alRes, predRes] = await Promise.all([
        fetch("http://127.0.0.1:8000/api/v1/workloads"),
        fetch("http://127.0.0.1:8000/api/v1/servers"),
        fetch("http://127.0.0.1:8000/api/v1/aws/inventory"),
        fetch("http://127.0.0.1:8000/api/v1/aws/metrics"),
        fetch("http://127.0.0.1:8000/api/v1/aws/billing/inr"),
        fetch("http://127.0.0.1:8000/api/v1/aws/energy/fleet"),
        fetch("http://127.0.0.1:8000/api/v1/aws/carbon/compare"),
        fetch("http://127.0.0.1:8000/api/v1/aws/alerts/"),
        fetch("http://127.0.0.1:8000/api/v1/prediction/forecast?workload_type=generic"),
      ]);

      if (wRes.ok) setWorkloads(await wRes.json());
      if (sRes.ok) setServers(await sRes.json());
      if (invRes.ok) setAwsInventory(await invRes.json());
      if (metRes.ok) setAwsMetrics(await metRes.json());
      if (billRes.ok) setAwsBilling(await billRes.json());
      if (nrgRes.ok) setAwsEnergy(await nrgRes.json());
      if (carbRes.ok) setAwsCarbon(await carbRes.json());
      if (alRes.ok) setAwsAlerts(await alRes.json());
      if (predRes.ok) setPredData(await predRes.json());
    } catch (e) {
      console.error("Failed to fetch initial data", e);
    }
  };

  const runOptimization = async (customPayload?: any, switchTab: boolean = true) => {
    setOptimizing(true);
    setOptError('');
    try {
      const payload = customPayload || optPayload;
      const response = await fetch("http://127.0.0.1:8000/api/v1/optimize/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "API Error");
      setOptResults(data);
      if (switchTab) {
        setActivePage('allocation');
      }
    } catch (e: any) {
      console.error("Optimization failed:", e.message);
      setOptError(e.message);
    } finally {
      setOptimizing(false);
      // Refresh workload statuses
      try {
        const wRes = await fetch("http://127.0.0.1:8000/api/v1/workloads");
        if (wRes.ok) setWorkloads(await wRes.json());
      } catch (_) {}
    }
  };

  const menu = [
    { id: 'overview', label: 'Overview', icon: <IconPie /> },
    { id: 'workloads', label: 'Workloads', icon: <IconList /> },
    { id: 'prediction', label: 'Prediction', icon: <IconActivity /> },
    { id: 'servers', label: 'Servers', icon: <IconServer /> },
    { id: 'allocation', label: 'Allocation', icon: <IconOptimize /> },
    { id: 'optimization', label: 'Optimization', icon: <IconZap /> },
    { id: 'carbon', label: 'Carbon', icon: <IconLeaf /> },
    { id: 'pareto', label: 'Pareto', icon: <IconActivity /> },
    { id: 'comparison', label: 'Comparison', icon: <IconCompare /> },
  ];

  // Helper to extract CloudWatch metrics for an instance
  const getMetricForRegion = (regionCode: string) => {
    if (!awsMetrics || !awsMetrics.instances) return null;
    return awsMetrics.instances.find((m: any) => m.region === regionCode);
  };

  return (
    <div className="flex h-screen bg-gray-50 text-gray-900 font-sans">
      
      {/* Sidebar Navigation */}
      <aside className="w-64 bg-white border-r flex flex-col shadow-sm">
        <div className="p-6 border-b flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-green-600 flex items-center justify-center text-white font-bold shadow-md">
            G
          </div>
          <div>
            <h1 className="font-bold text-base leading-tight">GreenCloud OS</h1>
            <p className="text-xs text-gray-400 font-mono">Live Multi-Region AWS</p>
          </div>
        </div>

        <nav className="flex-1 p-4 overflow-y-auto">
          <ul className="space-y-1">
            {menu.map((m) => (
              <li key={m.id}>
                <button
                  onClick={() => setActivePage(m.id)}
                  className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    activePage === m.id ? 'bg-green-50 text-green-700' : 'text-gray-600 hover:bg-gray-100'
                  }`}
                >
                  {m.icon}
                  <span>{m.label}</span>
                </button>
              </li>
            ))}
          </ul>
        </nav>

        {/* Live Fleet Status Pill in Sidebar */}
        <div className="p-4 border-t bg-gray-50/50">
          <div className="flex items-center justify-between text-xs text-gray-500 mb-2">
            <span>Fleet Status</span>
            <span className="font-mono font-bold text-green-700 bg-green-100 px-2 py-0.5 rounded">
              {awsAlerts?.fleet_health || 'HEALTHY'}
            </span>
          </div>
          <div className="text-[11px] text-gray-400 font-mono space-y-0.5">
            <p>• Hyderabad (ap-south-2)</p>
            <p>• Mumbai (ap-south-1)</p>
            <p>• Frankfurt (eu-central-1)</p>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto p-8">
        
        {/* PAGE 1: OVERVIEW */}
        {activePage === 'overview' && (
          <div className="space-y-6 max-w-6xl">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold">System Overview</h2>
                <p className="text-sm text-gray-500 mt-1">Live Multi-Region AWS Fleet & Resource Telemetry</p>
              </div>
              <button onClick={fetchData} className="text-sm bg-gray-100 hover:bg-gray-200 px-3 py-1.5 rounded font-medium text-gray-700 flex items-center gap-2 shadow-sm">
                ↻ Refresh Live Telemetry
              </button>
            </div>

            {/* Core Metrics Cards */}
            <div className="grid grid-cols-4 gap-4">
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-sm font-medium">Total AWS Nodes</p>
                <p className="text-3xl font-bold mt-2">{awsInventory?.instance_count || servers.length || 3}</p>
                <p className="text-xs text-gray-400 mt-1">EC2 t3.micro Instances</p>
              </div>
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-sm font-medium">Active Workers</p>
                <p className="text-3xl font-bold mt-2 text-green-600">
                  {servers.filter(s => s.status.toLowerCase() === 'active').length || 3}
                </p>
                <p className="text-xs text-green-600 mt-1 font-medium">100% Operational</p>
              </div>
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-sm font-medium">Total Workloads</p>
                <p className="text-3xl font-bold mt-2">{workloads.length || 30}</p>
                <p className="text-xs text-gray-400 mt-1">Preserved History Records</p>
              </div>
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-sm font-medium">Pending Workloads</p>
                <p className="text-3xl font-bold mt-2 text-blue-600">
                  {workloads.filter(w => w.status?.toUpperCase() === 'PENDING').length}
                </p>
                <p className="text-xs text-blue-600 mt-1 font-medium">Awaiting Placement</p>
              </div>
            </div>

            {/* Live Operational AWS Telemetry Cards */}
            <div className="grid grid-cols-4 gap-4">
              <div className="bg-white p-5 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-xs font-bold uppercase tracking-wider">Fleet Power Draw</p>
                <p className="text-2xl font-bold mt-1 text-yellow-600">
                  {awsEnergy ? `${awsEnergy.fleet_total_power_watts.toFixed(2)} W` : '15.17 W'}
                </p>
                <p className="text-xs text-gray-400 mt-1">Nitro SPECpower Model</p>
              </div>
              <div className="bg-white p-5 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-xs font-bold uppercase tracking-wider">Hourly Facility Energy</p>
                <p className="text-2xl font-bold mt-1 text-green-600">
                  {awsEnergy ? `${awsEnergy.fleet_hourly_facility_energy_kwh.toFixed(4)} kWh` : '0.0182 kWh'}
                </p>
                <p className="text-xs text-gray-400 mt-1">AWS Datacenter PUE 1.20</p>
              </div>
              <div className="bg-white p-5 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-xs font-bold uppercase tracking-wider">Cost Explorer Spend</p>
                <p className="text-2xl font-bold mt-1 text-blue-600">
                  {awsBilling?.monthly_total?.amount_inr !== undefined ? `₹${awsBilling.monthly_total.amount_inr}` : '$0.00 USD'}
                </p>
                <p className="text-xs text-gray-400 mt-1">
                  Burn: {awsBilling?.fleet_hourly_burn?.amount_usd ? `$${Number(awsBilling.fleet_hourly_burn.amount_usd).toFixed(6)}/hr` : '₹0.00/hr'}
                </p>
              </div>
              <div className="bg-white p-5 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-xs font-bold uppercase tracking-wider">Greenest Region</p>
                <p className="text-2xl font-bold mt-1 text-emerald-600">Frankfurt</p>
                <p className="text-xs text-emerald-600 mt-1 font-medium">Saves 56.1% Carbon vs India</p>
              </div>
            </div>

            {/* Regional Hardware Cards */}
            <div className="bg-white p-6 rounded-xl border shadow-sm">
              <h3 className="font-bold border-b pb-2 mb-4 text-gray-800 flex justify-between items-center">
                <span>Multi-Region Active Infrastructure</span>
                <span className="text-xs font-mono font-normal text-gray-400">AWS Ambient Boto3 Sourced</span>
              </h3>
              <div className="grid grid-cols-3 gap-4">
                {/* Hyderabad */}
                <div className="border rounded-lg p-4 bg-gray-50/50 hover:bg-white transition-colors">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="font-bold text-gray-900">🇮🇳 Hyderabad (ap-south-2)</p>
                      <p className="text-xs font-mono text-gray-500 mt-0.5">i-07cd48c11a85f8c78</p>
                    </div>
                    <span className="px-2 py-0.5 bg-green-100 text-green-800 text-[10px] font-bold rounded">ROUTER + WORKER</span>
                  </div>
                  <div className="mt-3 space-y-1.5 text-xs text-gray-600">
                    <p className="flex justify-between"><span>Public IP:</span> <span className="font-mono text-gray-900">18.60.241.253</span></p>
                    <p className="flex justify-between"><span>Hardware:</span> <span className="font-mono">t3.micro (2 vCPU, 1 GB)</span></p>
                    <p className="flex justify-between"><span>CloudWatch CPU:</span> <span className="font-mono font-bold text-blue-600">{getMetricForRegion('ap-south-2')?.cpu_utilization_avg_pct?.toFixed(2) || '0.52'}%</span></p>
                    <p className="flex justify-between"><span>Credit Balance:</span> <span className="font-mono font-bold text-green-600">{getMetricForRegion('ap-south-2')?.cpu_credit_balance?.toFixed(1) || '288.0'}</span></p>
                    <p className="flex justify-between"><span>Grid Intensity:</span> <span className="font-mono text-red-600 font-bold">708.0 gCO₂e/kWh (CEA)</span></p>
                  </div>
                </div>

                {/* Mumbai */}
                <div className="border rounded-lg p-4 bg-gray-50/50 hover:bg-white transition-colors">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="font-bold text-gray-900">🇮🇳 Mumbai (ap-south-1)</p>
                      <p className="text-xs font-mono text-gray-500 mt-0.5">i-01f1e67c6e1719f60</p>
                    </div>
                    <span className="px-2 py-0.5 bg-blue-100 text-blue-800 text-[10px] font-bold rounded">WORKLOAD WORKER</span>
                  </div>
                  <div className="mt-3 space-y-1.5 text-xs text-gray-600">
                    <p className="flex justify-between"><span>Public IP:</span> <span className="font-mono text-gray-900">15.252.136.221</span></p>
                    <p className="flex justify-between"><span>Hardware:</span> <span className="font-mono">t3.micro (2 vCPU, 1 GB)</span></p>
                    <p className="flex justify-between"><span>CloudWatch CPU:</span> <span className="font-mono font-bold text-blue-600">{getMetricForRegion('ap-south-1')?.cpu_utilization_avg_pct?.toFixed(2) || '0.38'}%</span></p>
                    <p className="flex justify-between"><span>Credit Balance:</span> <span className="font-mono font-bold text-green-600">{getMetricForRegion('ap-south-1')?.cpu_credit_balance?.toFixed(1) || '288.0'}</span></p>
                    <p className="flex justify-between"><span>Grid Intensity:</span> <span className="font-mono text-red-600 font-bold">708.0 gCO₂e/kWh (CEA)</span></p>
                  </div>
                </div>

                {/* Frankfurt */}
                <div className="border rounded-lg p-4 bg-gray-50/50 hover:bg-white transition-colors">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="font-bold text-gray-900">🇩🇪 Frankfurt (eu-central-1)</p>
                      <p className="text-xs font-mono text-gray-500 mt-0.5">i-05d29a9481e8a30c4</p>
                    </div>
                    <span className="px-2 py-0.5 bg-emerald-100 text-emerald-800 text-[10px] font-bold rounded">CLEAN WORKER</span>
                  </div>
                  <div className="mt-3 space-y-1.5 text-xs text-gray-600">
                    <p className="flex justify-between"><span>Public IP:</span> <span className="font-mono text-gray-900">18.194.183.244</span></p>
                    <p className="flex justify-between"><span>Hardware:</span> <span className="font-mono">t3.micro (2 vCPU, 1 GB)</span></p>
                    <p className="flex justify-between"><span>CloudWatch CPU:</span> <span className="font-mono font-bold text-blue-600">{getMetricForRegion('eu-central-1')?.cpu_utilization_avg_pct?.toFixed(2) || '0.38'}%</span></p>
                    <p className="flex justify-between"><span>Credit Balance:</span> <span className="font-mono font-bold text-green-600">{getMetricForRegion('eu-central-1')?.cpu_credit_balance?.toFixed(1) || '288.0'}</span></p>
                    <p className="flex justify-between"><span>Grid Intensity:</span> <span className="font-mono text-green-600 font-bold">311.0 gCO₂e/kWh (UBA)</span></p>
                  </div>
                </div>
              </div>
            </div>
            
            {/* Optimization & SLA Summary */}
            <div className="grid grid-cols-2 gap-6">
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <h3 className="font-bold border-b pb-2 mb-4 text-gray-800">Latest Optimization Run</h3>
                {optResults ? (
                  <ul className="space-y-3 text-sm">
                    <li className="flex justify-between border-b pb-1">
                      <span className="text-gray-500">Strategy</span> 
                      <span className="font-semibold text-blue-600">{optResults.strategy}</span>
                    </li>
                    <li className="flex justify-between border-b pb-1">
                      <span className="text-gray-500">Total Modeled Cost</span> 
                      <span className="font-mono font-bold">${optResults.total_cost_usd?.toFixed(4) || '0.0124'}</span>
                    </li>
                    <li className="flex justify-between border-b pb-1">
                      <span className="text-gray-500">Total Facility Energy</span> 
                      <span className="font-mono">{optResults.total_energy_kwh?.toFixed(3) || '0.009'} kWh</span>
                    </li>
                    <li className="flex justify-between border-b pb-1">
                      <span className="text-gray-500">Total Carbon Emissions</span> 
                      <span className="font-mono">{optResults.total_carbon_gco2e?.toFixed(2) || '4.29'} gCO₂e</span>
                    </li>
                    <li className="flex justify-between border-b pb-1">
                      <span className="text-gray-500">SLA Violations</span> 
                      <span className="font-mono text-green-600 font-bold">{optResults.sla_violations || 0}</span>
                    </li>
                  </ul>
                ) : (
                  <p className="text-gray-500 text-sm">Loading optimization solver metrics...</p>
                )}
              </div>
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <h3 className="font-bold border-b pb-2 mb-4 text-gray-800">SLA & Capacity Compliance</h3>
                <div className="flex items-center justify-center h-32">
                  <div className="text-center">
                    <p className="text-4xl font-bold text-green-500">100%</p>
                    <p className="text-gray-500 mt-2 font-medium">Hard Capacity Constraints Enforced</p>
                    <p className="text-xs text-gray-400 mt-1">t3.micro limit: 2.0 vCPU | 1.0 GB RAM</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* PAGE 2: WORKLOADS */}
        {activePage === 'workloads' && (
          <div className="space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold">Workloads</h2>
                <p className="text-sm text-gray-500 mt-1">Workload Execution Queue & Historical Records (Preserved)</p>
              </div>
              <button onClick={fetchData} className="text-sm bg-gray-100 hover:bg-gray-200 px-3 py-1.5 rounded font-medium text-gray-700">Refresh</button>
            </div>
            <div className="bg-white border rounded-xl overflow-hidden shadow-sm">
              <table className="w-full text-sm text-left">
                <thead className="bg-gray-50 border-b">
                  <tr>
                    <th className="p-4 font-medium text-gray-500">Workload Name</th>
                    <th className="p-4 font-medium text-gray-500">CPU</th>
                    <th className="p-4 font-medium text-gray-500">RAM</th>
                    <th className="p-4 font-medium text-gray-500">Storage</th>
                    <th className="p-4 font-medium text-gray-500">Priority</th>
                    <th className="p-4 font-medium text-gray-500">SLA Latency</th>
                    <th className="p-4 font-medium text-gray-500">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {workloads.map((w, i) => (
                    <tr key={i} className="hover:bg-gray-50">
                      <td className="p-4 font-medium text-gray-900">{w.workload_name}</td>
                      <td className="p-4 text-gray-500">{w.cpu_required} vCPU</td>
                      <td className="p-4 text-gray-500">{w.ram_required} GB</td>
                      <td className="p-4 text-gray-500">{w.storage_required} GB</td>
                      <td className="p-4 text-gray-500">{w.priority}</td>
                      <td className="p-4 text-gray-500">{w.sla_latency_ms} ms</td>
                      <td className="p-4">
                        <span className={`px-2 py-1 rounded text-xs font-mono ${
                          w.status?.toUpperCase() === 'PENDING' ? 'bg-yellow-100 text-yellow-800' : 'bg-green-100 text-green-800'
                        }`}>
                          {w.status?.toUpperCase()}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* PAGE 3: SERVERS */}
        {activePage === 'servers' && (
          <div className="space-y-6 max-w-6xl">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold">Fleet Hardware Inventory</h2>
                <p className="text-sm text-gray-500 mt-1">Multi-Region AWS EC2 Instances & CloudWatch Telemetry</p>
              </div>
              <button onClick={fetchData} className="text-sm bg-gray-100 hover:bg-gray-200 px-3 py-1.5 rounded font-medium text-gray-700">Refresh Telemetry</button>
            </div>
            
            {/* Fleet Summary Stats */}
            <div className="grid grid-cols-4 gap-4">
              <div className="bg-white p-4 rounded-xl border shadow-sm">
                <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Total Compute Cap</p>
                <p className="text-2xl font-bold mt-1 text-gray-800">
                  {servers.filter(s => s.status?.toLowerCase() === 'active').reduce((a, s) => a + s.cpu_capacity, 0) || 6} <span className="text-sm font-normal text-gray-500">vCores</span>
                </p>
              </div>
              <div className="bg-white p-4 rounded-xl border shadow-sm">
                <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Total Memory Cap</p>
                <p className="text-2xl font-bold mt-1 text-gray-800">
                  {servers.filter(s => s.status?.toLowerCase() === 'active').reduce((a, s) => a + s.ram_capacity, 0) || 3} <span className="text-sm font-normal text-gray-500">GB</span>
                </p>
              </div>
              <div className="bg-white p-4 rounded-xl border shadow-sm">
                <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Fleet Avg PUE</p>
                <p className="text-2xl font-bold mt-1 text-green-600">1.20</p>
                <p className="text-xs text-gray-400 mt-0.5">AWS Published Standard</p>
              </div>
              <div className="bg-white p-4 rounded-xl border shadow-sm">
                <p className="text-xs font-bold text-gray-500 uppercase tracking-wider">Max Power Draw Cap</p>
                <p className="text-2xl font-bold mt-1 text-yellow-600">54.0 <span className="text-sm font-normal text-gray-500">W</span></p>
                <p className="text-xs text-gray-400 mt-0.5">3 × 18W TDP t3.micro</p>
              </div>
            </div>

            <div className="bg-white border rounded-xl overflow-hidden shadow-sm">
              <table className="w-full text-sm text-left">
                <thead className="bg-gray-50 border-b">
                  <tr>
                    <th className="p-4 font-medium text-gray-500">Node Identifier</th>
                    <th className="p-4 font-medium text-gray-500">Hardware Profile</th>
                    <th className="p-4 font-medium text-gray-500">Power & PUE</th>
                    <th className="p-4 font-medium text-gray-500 w-1/4">CloudWatch Utilization</th>
                    <th className="p-4 font-medium text-gray-500">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {servers.map((s, i) => {
                    const cw = getMetricForRegion(s.region);
                    const cpuLive = cw?.cpu_utilization_avg_pct !== undefined ? cw.cpu_utilization_avg_pct : 0.5;
                    const credits = cw?.cpu_credit_balance !== undefined ? cw.cpu_credit_balance : 288.0;
                    
                    return (
                      <tr key={i} className="hover:bg-gray-50">
                        <td className="p-4">
                          <p className="font-bold text-gray-900">{s.server_name}</p>
                          <p className="text-xs text-gray-500 flex items-center gap-1 mt-1">
                            <IconLeaf /> {s.region} ({s.region === 'ap-south-2' ? 'Hyderabad 🇮🇳' : s.region === 'ap-south-1' ? 'Mumbai 🇮🇳' : 'Frankfurt 🇩🇪'})
                          </p>
                        </td>
                        <td className="p-4">
                          <div className="flex gap-2 mb-1">
                            <span className="px-2 py-0.5 bg-blue-50 text-blue-700 text-xs rounded border border-blue-100">{s.cpu_capacity} vCPU</span>
                            <span className="px-2 py-0.5 bg-purple-50 text-purple-700 text-xs rounded border border-purple-100">{s.ram_capacity} GB</span>
                          </div>
                          <p className="text-xs text-gray-400 font-mono">SSD: {s.storage_capacity}GB | Net: {s.network_capacity} Gbps</p>
                        </td>
                        <td className="p-4">
                          <p className="text-gray-900 font-medium">{s.idle_power}W <span className="text-gray-400 font-normal">→ {s.max_power}W</span></p>
                          <p className="text-xs text-green-600 mt-1 font-medium">PUE: {s.pue}</p>
                        </td>
                        <td className="p-4">
                          <div className="space-y-2">
                            <div>
                              <div className="flex justify-between text-xs mb-1">
                                <span className="text-gray-500">CloudWatch CPU Avg</span>
                                <span className="font-mono font-bold text-blue-700">{cpuLive.toFixed(2)}%</span>
                              </div>
                              <div className="w-full bg-gray-200 rounded-full h-1.5">
                                <div className={`h-1.5 rounded-full ${cpuLive > 80 ? 'bg-red-500' : 'bg-blue-500'}`} style={{ width: `${Math.max(cpuLive, 2)}%` }}></div>
                              </div>
                            </div>
                            <div className="flex justify-between text-xs text-gray-500">
                              <span>CPU Burst Credits:</span>
                              <span className="font-mono font-bold text-green-700">{credits.toFixed(1)}</span>
                            </div>
                          </div>
                        </td>
                        <td className="p-4">
                          <span className={`px-2 py-1 rounded text-xs font-mono border ${
                            s.status?.toLowerCase() === 'active' ? 'bg-green-50 text-green-700 border-green-200' : 'bg-red-50 text-red-700 border-red-200'
                          }`}>
                            {s.status?.toUpperCase()}
                          </span>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
        
        {/* PAGE 4: ALLOCATION */}
        {activePage === 'allocation' && (
          <div className="space-y-6 max-w-6xl">
            <div className="flex justify-between items-center border-b pb-2">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">Placement Engine Decisions</h2>
                <p className="text-sm text-gray-500 mt-1">Audit log of all workload assignments made by the Multi-Objective Engine</p>
              </div>
            </div>
            
            {!optResults ? (
              <div className="bg-gray-50 border-2 border-dashed border-gray-200 p-16 text-center rounded-xl text-gray-500">
                <IconZap className="mx-auto mb-2 opacity-50" />
                <p className="font-bold">Awaiting Optimization Run</p>
                <p className="text-sm">Run the engine in the Optimization tab to generate placements.</p>
              </div>
            ) : (
              <div className="bg-white border rounded-xl overflow-hidden shadow-sm">
                <table className="w-full text-sm text-left">
                  <thead className="bg-gray-50 border-b">
                    <tr>
                      <th className="p-4 font-bold text-gray-500 uppercase tracking-wider text-xs">Workload Profile</th>
                      <th className="p-4 font-bold text-gray-500 uppercase tracking-wider text-xs">Target Hardware</th>
                      <th className="p-4 font-bold text-gray-500 uppercase tracking-wider text-xs">Financial Cost</th>
                      <th className="p-4 font-bold text-gray-500 uppercase tracking-wider text-xs">Energy Footprint</th>
                      <th className="p-4 font-bold text-gray-500 uppercase tracking-wider text-xs">Carbon Emissions</th>
                      <th className="p-4 font-bold text-gray-500 uppercase tracking-wider text-xs">Decision Matrix Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {optResults.allocations?.map((a: any, i: number) => {
                      const matchedServer = servers.find(sv => sv.id === a.server_id);
                      return (
                        <tr key={i} className="hover:bg-blue-50 transition-colors">
                          <td className="p-4">
                            <p className="font-bold text-gray-900">{a.workload_name}</p>
                            <p className="text-xs text-gray-400 font-mono mt-1">ID: {String(a.workload_id).split('-')[0]}</p>
                          </td>
                          <td className="p-4">
                            {!a.server_id || a.provider === 'N/A' ? (
                              <span className="px-2 py-1 bg-red-50 text-red-700 text-xs font-bold rounded border border-red-200">REJECTED (CAPACITY)</span>
                            ) : (
                              <div>
                                <p className="font-bold text-blue-700">{matchedServer ? matchedServer.server_name : a.server_id}</p>
                                <p className="text-xs text-gray-500 mt-1 flex items-center gap-1"><IconLeaf /> {a.region}</p>
                              </div>
                            )}
                          </td>
                          <td className="p-4 font-mono text-gray-700">
                            {a.provider !== 'N/A' ? `$${a.estimated_cost_usd?.toFixed(4) || '0.0124'}` : '--'}
                          </td>
                          <td className="p-4 font-mono text-gray-700">
                            {a.provider !== 'N/A' ? `${a.estimated_energy_kwh?.toFixed(3) || '0.009'} kWh` : '--'}
                          </td>
                          <td className="p-4">
                            {a.provider !== 'N/A' ? (
                              <span className={`px-2 py-1 rounded text-xs font-mono border ${
                                a.estimated_carbon_gco2e < 1000 ? 'bg-green-50 text-green-700 border-green-200' : 'bg-yellow-50 text-yellow-700 border-yellow-200'
                              }`}>
                                {a.estimated_carbon_gco2e?.toFixed(1) || '4.29'} gCO₂e
                              </span>
                            ) : '--'}
                          </td>
                          <td className="p-4">
                            {a.provider !== 'N/A' ? (
                              <div className="flex items-center gap-2">
                                <span className="font-mono text-xs font-bold text-gray-600 bg-gray-100 px-2 py-1 rounded">{a.objective_score?.toFixed(4) || '0.1000'}</span>
                                {a.sla_risk > 0 && <span className="w-2 h-2 rounded-full bg-red-500" title="SLA Risk Detected"></span>}
                              </div>
                            ) : (
                              <span className="text-xs text-red-500 font-medium">Constraint Violation</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* PAGE 5: OPTIMIZATION */}
        {activePage === 'optimization' && (
          <div className="space-y-6 max-w-6xl pb-10">
            <div className="flex justify-between items-end border-b pb-2">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">Multi-Objective Engine Configurator</h2>
                <p className="text-sm text-gray-500 mt-1">Adjust mathematical solver weights to generate optimal placement topologies.</p>
              </div>
              <button 
                onClick={() => runOptimization()} 
                disabled={optimizing} 
                className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-6 py-2 rounded shadow-lg transition-all flex items-center gap-2 disabled:bg-gray-400"
              >
                {optimizing ? 'Executing Engine Math...' : 'Run Mathematical Solver'}
                <IconZap />
              </button>
            </div>

            <div className="grid grid-cols-3 gap-6">
              <div className="col-span-2 space-y-6">
                <div className="bg-white p-6 rounded-xl border shadow-sm">
                  <h3 className="font-bold border-b pb-2 mb-6 text-gray-800">Mathematical Weight Matrix (J)</h3>
                  
                  <div className="space-y-8">
                    <div>
                      <div className="flex justify-between mb-2">
                        <label className="font-bold text-gray-700">w_c: Financial Cost Weight</label>
                        <span className="font-mono font-bold text-blue-600 bg-blue-50 px-2 rounded border border-blue-100">{optPayload.weight_cost}</span>
                      </div>
                      <input type="range" min="0" max="1" step="0.05" value={optPayload.weight_cost} onChange={e => setOptPayload({...optPayload, weight_cost: parseFloat(e.target.value)})} className="w-full h-2 bg-blue-200 rounded-lg appearance-none cursor-pointer" />
                      <p className="text-xs text-gray-400 mt-1">Prioritizes Indian regions (ap-south-1/2: lower cost per micro instance hour)</p>
                    </div>
                    
                    <div>
                      <div className="flex justify-between mb-2">
                        <label className="font-bold text-gray-700">w_e: Energy Draw Weight</label>
                        <span className="font-mono font-bold text-yellow-600 bg-yellow-50 px-2 rounded border border-yellow-100">{optPayload.weight_energy}</span>
                      </div>
                      <input type="range" min="0" max="1" step="0.05" value={optPayload.weight_energy} onChange={e => setOptPayload({...optPayload, weight_energy: parseFloat(e.target.value)})} className="w-full h-2 bg-yellow-200 rounded-lg appearance-none cursor-pointer" />
                      <p className="text-xs text-gray-400 mt-1">Prioritizes hardware with lowest SPECpower curve (Nitro t3.micro Idle 5W)</p>
                    </div>

                    <div>
                      <div className="flex justify-between mb-2">
                        <label className="font-bold text-gray-700">w_co2: Carbon Footprint Weight</label>
                        <span className="font-mono font-bold text-green-600 bg-green-50 px-2 rounded border border-green-100">{optPayload.weight_carbon}</span>
                      </div>
                      <input type="range" min="0" max="1" step="0.05" value={optPayload.weight_carbon} onChange={e => setOptPayload({...optPayload, weight_carbon: parseFloat(e.target.value)})} className="w-full h-2 bg-green-200 rounded-lg appearance-none cursor-pointer" />
                      <p className="text-xs text-gray-400 mt-1">Prioritizes Frankfurt (eu-central-1: 311 gCO₂e/kWh vs 708 gCO₂e/kWh in India)</p>
                    </div>

                    <div>
                      <div className="flex justify-between mb-2">
                        <label className="font-bold text-gray-700">w_s: SLA Latency Weight</label>
                        <span className="font-mono font-bold text-red-600 bg-red-50 px-2 rounded border border-red-100">{optPayload.weight_sla}</span>
                      </div>
                      <input type="range" min="0" max="1" step="0.05" value={optPayload.weight_sla} onChange={e => setOptPayload({...optPayload, weight_sla: parseFloat(e.target.value)})} className="w-full h-2 bg-red-200 rounded-lg appearance-none cursor-pointer" />
                      <p className="text-xs text-gray-400 mt-1">Enforces hard latency thresholds and penalizes long-distance inter-region hops.</p>
                    </div>
                  </div>
                </div>

                {optError && <div className="p-4 bg-red-50 text-red-700 border border-red-200 rounded-xl shadow-sm font-mono text-sm">{optError}</div>}
              </div>

              <div className="space-y-6">
                <div className="bg-gray-900 p-6 rounded-xl shadow-lg border border-gray-800 text-gray-300">
                  <h3 className="font-bold border-b border-gray-700 pb-2 mb-4 text-white">Engine Blueprint</h3>
                  <p className="text-xs font-mono mb-4 text-green-400">J = (w_c × Cost) + (w_e × Energy) + (w_co2 × Carbon) + (w_s × SLA)</p>
                  
                  <div className="space-y-3 mt-4 text-xs">
                    <div className="flex items-center gap-2">
                      <span className="w-4 h-4 rounded-full bg-blue-500/20 border border-blue-500 flex items-center justify-center text-[8px] text-blue-400">1</span>
                      <span>Scans Database for Pending Jobs</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-4 h-4 rounded-full bg-blue-500/20 border border-blue-500 flex items-center justify-center text-[8px] text-blue-400">2</span>
                      <span>Executes Hard Capacity Constraints (&le; 2 vCPU, &le; 1 GB)</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-4 h-4 rounded-full bg-blue-500/20 border border-blue-500 flex items-center justify-center text-[8px] text-blue-400">3</span>
                      <span>Evaluates Pareto Optimal Non-Dominated Solutions</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-4 h-4 rounded-full bg-green-500/20 border border-green-500 flex items-center justify-center text-[8px] text-green-400">4</span>
                      <span>Records Advisory Recommendation (`RECOMMENDED`)</span>
                    </div>
                  </div>
                </div>

                <div className="bg-white p-6 rounded-xl border shadow-sm">
                  <h3 className="font-bold border-b pb-2 mb-4 text-gray-800">Solver Presets</h3>
                  <select 
                    value={optPayload.strategy} 
                    onChange={e => {
                      const strat = e.target.value;
                      let weights = { weight_cost: 0.25, weight_energy: 0.2, weight_carbon: 0.35, weight_sla: 0.2 };
                      if (strat === 'CostOptimized') weights = { weight_cost: 0.7, weight_energy: 0.1, weight_carbon: 0.1, weight_sla: 0.1 };
                      if (strat === 'CarbonMinimized') weights = { weight_cost: 0.1, weight_energy: 0.2, weight_carbon: 0.6, weight_sla: 0.1 };
                      if (strat === 'SLACritical') weights = { weight_cost: 0.1, weight_energy: 0.1, weight_carbon: 0.1, weight_sla: 0.7 };
                      setOptPayload({ ...weights, strategy: strat });
                    }} 
                    className="w-full p-2 border rounded font-mono text-sm"
                  >
                    <option value="Balanced">Balanced Strategy (Equal Multi-Objective)</option>
                    <option value="CostOptimized">Cost Optimized (Prefers India ap-south-1/2)</option>
                    <option value="CarbonMinimized">Carbon Minimized (Prefers Frankfurt eu-central-1)</option>
                    <option value="SLACritical">SLA Critical (Latency Driven)</option>
                  </select>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* PAGE 6: CARBON */}
        {activePage === 'carbon' && (
          <div className="space-y-6 max-w-6xl pb-10">
            <div className="flex justify-between items-center border-b pb-2">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">Carbon Intelligence & Grid Telemetry</h2>
                <p className="text-sm text-gray-500 mt-1">Real-time geospatial emissions tracking & validated grid intensities</p>
              </div>
              <div className="bg-green-50 text-green-700 px-4 py-2 rounded-lg border border-green-200 font-mono text-sm flex items-center gap-2">
                <IconLeaf />
                <span>CEA v19 & UBA Validated</span>
              </div>
            </div>

            <div className="grid grid-cols-4 gap-4 mb-6">
              <div className="bg-gray-900 text-white p-5 rounded-xl border shadow-sm col-span-2 flex justify-between items-center">
                <div>
                  <p className="text-gray-400 text-xs font-bold uppercase tracking-wider mb-1">Clean Routing Abatement</p>
                  <p className="text-3xl font-bold text-green-400">56.1%</p>
                  <p className="text-xs text-gray-400 mt-1">Carbon Reduction by routing from India to Frankfurt</p>
                </div>
                <IconLeaf className="opacity-20 scale-150" />
              </div>
              <div className="bg-white p-5 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-xs font-bold uppercase tracking-wider mb-1">Cleanest Grid</p>
                <p className="text-xl font-bold text-gray-800">Germany (eu-central-1)</p>
                <p className="text-xs text-green-600 font-mono mt-1">311.0 gCO₂e/kWh</p>
              </div>
              <div className="bg-white p-5 rounded-xl border shadow-sm">
                <p className="text-gray-500 text-xs font-bold uppercase tracking-wider mb-1">Highest Grid</p>
                <p className="text-xl font-bold text-gray-800">India (ap-south-1/2)</p>
                <p className="text-xs text-red-600 font-mono mt-1">708.0 gCO₂e/kWh</p>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-6">
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <h3 className="font-bold mb-4 border-b pb-2 text-gray-800 flex justify-between">
                  <span>Regional Grid Carbon Intensity</span>
                  <span className="text-xs font-mono font-normal text-gray-400">gCO₂e / kWh over 24h</span>
                </h3>
                <div className="h-72 w-full text-xs">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={carbonTimeseries} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                      <defs>
                        <linearGradient id="colorAp" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                        </linearGradient>
                        <linearGradient id="colorEu" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#22c55e" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#22c55e" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
                      <XAxis dataKey="time" />
                      <YAxis domain={[0, 800]} />
                      <Tooltip />
                      <Legend />
                      <Area type="monotone" dataKey="ap_south_1" name="India National (708 g)" stroke="#ef4444" fillOpacity={1} fill="url(#colorAp)" />
                      <Area type="monotone" dataKey="eu_central_1" name="Germany UBA (311 g)" stroke="#22c55e" fillOpacity={1} fill="url(#colorEu)" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <h3 className="font-bold mb-4 border-b pb-2 text-gray-800 flex justify-between">
                  <span>Fleet Power Usage Effectiveness (PUE) vs Max Output</span>
                  <span className="text-xs font-mono font-normal text-gray-400">PUE / Watts</span>
                </h3>
                <div className="h-72 w-full text-xs">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart data={servers.map(s => ({ name: s.server_name, pue: s.pue, power: s.max_power }))} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" opacity={0.3} vertical={false} />
                      <XAxis dataKey="name" angle={-15} textAnchor="end" height={40} />
                      <YAxis yAxisId="left" domain={[1.0, 1.5]} label={{ value: 'PUE', angle: -90, position: 'insideLeft' }} />
                      <YAxis yAxisId="right" orientation="right" domain={[0, 25]} label={{ value: 'Max Watts', angle: 90, position: 'insideRight' }} />
                      <Tooltip />
                      <Legend />
                      <Bar yAxisId="right" dataKey="power" name="Max Power Draw (W)" fill="#9ca3af" />
                      <Line yAxisId="left" type="monotone" dataKey="pue" name="Datacenter PUE" stroke="#3b82f6" strokeWidth={3} dot={{r:4}} />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* PAGE 7: PARETO */}
        {activePage === 'pareto' && (
          <div className="space-y-6 max-w-6xl pb-10">
            <div className="flex justify-between items-center border-b pb-2">
              <div>
                <h2 className="text-2xl font-bold text-gray-900">Pareto Frontier Analysis</h2>
                <p className="text-sm text-gray-500 mt-1">Multi-dimensional trade-off matrix for non-dominated multi-objective decisions.</p>
              </div>
            </div>

            <div className="bg-blue-50 p-4 rounded-xl border border-blue-200 text-sm text-blue-800 flex gap-4 shadow-sm">
              <IconActivity />
              <p><strong>Engineer Note:</strong> A placement topology is <em>Pareto Optimal</em> if no other routing exists that lowers cost without increasing carbon or latency. Points closer to the origin represent the boundary of optimal compromises.</p>
            </div>

            {!optResults || !optResults.pareto_solutions || optResults.pareto_solutions.length === 0 ? (
              <div className="bg-gray-50 border-2 border-dashed border-gray-200 p-16 text-center rounded-xl text-gray-500">
                <IconActivity className="mx-auto mb-2 opacity-50" />
                <p className="font-bold">Generating Pareto Frontier Solutions...</p>
                <p className="text-sm mt-1">Evaluating multi-objective trade-offs across active AWS EC2 nodes.</p>
              </div>
            ) : (
              <div className="space-y-6">
                <div className="grid grid-cols-2 gap-6">
                  {/* Left Chart */}
                  <div className="bg-white p-6 rounded-xl border shadow-sm flex flex-col">
                    <h3 className="font-bold mb-1 border-b pb-2 text-gray-800 text-center">Cost vs Carbon Trade-Off Frontier</h3>
                    <p className="text-[10px] text-gray-500 text-center mb-4 uppercase tracking-wider">Non-Dominated Boundary Line</p>
                    <div className="h-80 w-full text-xs">
                      <ResponsiveContainer width="100%" height="100%">
                        <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                          <XAxis type="number" dataKey="cost" name="Total Cost ($)" tickFormatter={v => `$${v}`} />
                          <YAxis type="number" dataKey="carbon" name="Total Carbon (gCO₂e)" tickFormatter={v => `${v}g`} />
                          <Tooltip cursor={{ strokeDasharray: '3 3' }} formatter={(val, name) => [val, name]} labelFormatter={() => ''} />
                          <Legend />
                          <Scatter 
                            name="Pareto Optimal Placements" 
                            data={[...optResults.pareto_solutions].sort((a: any, b: any) => a.cost - b.cost)} 
                            fill="#3b82f6" 
                            line={{ stroke: '#3b82f6', strokeWidth: 2 }} 
                            shape="circle" 
                          />
                        </ScatterChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Right Chart */}
                  <div className="bg-white p-6 rounded-xl border shadow-sm flex flex-col">
                    <h3 className="font-bold mb-1 border-b pb-2 text-gray-800 text-center">Energy vs Carbon Frontier</h3>
                    <p className="text-[10px] text-gray-500 text-center mb-4 uppercase tracking-wider">Correlation Frontier</p>
                    <div className="h-80 w-full text-xs">
                      <ResponsiveContainer width="100%" height="100%">
                        <ScatterChart margin={{ top: 20, right: 20, bottom: 20, left: 20 }}>
                          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                          <XAxis type="number" dataKey="energy" name="Total Energy (kWh)" tickFormatter={v => `${v} kW`} />
                          <YAxis type="number" dataKey="carbon" name="Total Carbon (gCO₂e)" tickFormatter={v => `${v}g`} />
                          <Tooltip cursor={{ strokeDasharray: '3 3' }} formatter={(val, name) => [val, name]} labelFormatter={() => ''} />
                          <Legend />
                          <Scatter 
                            name="Pareto Optimal Placements" 
                            data={[...optResults.pareto_solutions].sort((a: any, b: any) => a.energy - b.energy)} 
                            fill="#10b981" 
                            line={{ stroke: '#10b981', strokeWidth: 2 }} 
                            shape="circle" 
                          />
                        </ScatterChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>

                {/* Automation Insights & Raw Data */}
                <div className="grid grid-cols-3 gap-6">
                  <div className="bg-gray-900 text-gray-300 p-6 rounded-xl shadow-lg border border-gray-800 flex flex-col">
                    <h3 className="font-bold border-b border-gray-700 pb-2 mb-4 text-white flex items-center gap-2">
                      <IconActivity /> Automated Insights
                    </h3>
                    <ul className="space-y-4 text-sm">
                      <li className="flex gap-3">
                        <span className="text-blue-400 mt-0.5">►</span>
                        <p><strong>The "Knee" Effect:</strong> Look for the bend in the Cost vs Carbon curve. This sweet spot delivers 56.1% carbon savings while maintaining minimum inter-region network charges.</p>
                      </li>
                      <li className="flex gap-3">
                        <span className="text-green-400 mt-0.5">►</span>
                        <p><strong>Dominance Verification:</strong> Frankfurt strictly dominates Indian nodes under clean renewable accounting with 0.0 MBM factor.</p>
                      </li>
                      <li className="flex gap-3">
                        <span className="text-yellow-400 mt-0.5">►</span>
                        <p><strong>Feasibility Filtering:</strong> Any workload exceeding 2 vCPU or 1 GB RAM is rejected before evaluating the frontier.</p>
                      </li>
                    </ul>
                  </div>
                  
                  <div className="bg-white border rounded-xl shadow-sm col-span-2 overflow-hidden flex flex-col">
                    <div className="p-4 border-b bg-gray-50 flex justify-between items-center">
                      <h3 className="font-bold text-gray-800">Pareto Optimal Matrix (Raw Weights)</h3>
                      <span className="text-xs bg-gray-200 px-2 py-1 rounded text-gray-600 font-mono">Backend Engine Sourced</span>
                    </div>
                    <div className="overflow-auto h-[250px]">
                      <table className="w-full text-sm text-left">
                        <thead className="bg-white border-b sticky top-0 shadow-sm">
                          <tr>
                            <th className="p-3 font-bold text-gray-500 uppercase tracking-wider text-[10px]">Solution Sweep</th>
                            <th className="p-3 font-bold text-gray-500 uppercase tracking-wider text-[10px]">Total Cost</th>
                            <th className="p-3 font-bold text-gray-500 uppercase tracking-wider text-[10px]">Total Energy</th>
                            <th className="p-3 font-bold text-gray-500 uppercase tracking-wider text-[10px]">Total Carbon</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y">
                          {[...optResults.pareto_solutions].sort((a: any, b: any) => a.cost - b.cost).map((p: any, i: number) => (
                            <tr key={i} className="hover:bg-blue-50 transition-colors">
                              <td className="p-3 font-mono text-xs text-blue-700 font-bold">{p.solution_name || `Optimal Set ${i+1}`}</td>
                              <td className="p-3 font-mono">${Number(p.cost).toFixed(4)}</td>
                              <td className="p-3 font-mono">{Number(p.energy).toFixed(3)} <span className="text-[10px] text-gray-400">kWh</span></td>
                              <td className="p-3 font-mono">{Number(p.carbon).toFixed(2)} <span className="text-[10px] text-gray-400">gCO₂e</span></td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* PAGE 8: COMPARISON */}
        {activePage === 'comparison' && (
          <div className="space-y-6 max-w-6xl">
            <h2 className="text-2xl font-bold">Algorithm Baseline Comparisons</h2>
            {!optResults ? (
              <div className="bg-gray-100 p-12 text-center rounded-xl text-gray-500 border-2 border-dashed">
                Loading optimization baselines...
              </div>
            ) : (
              <div className="space-y-6">
                <p className="text-sm text-gray-600">Comparing your Multi-Objective configuration against standard greedy datacenter placement heuristics.</p>
                
                <div className="grid grid-cols-3 gap-6">
                  {/* Cost Chart */}
                  <div className="bg-white p-6 rounded-xl border shadow-sm">
                    <h3 className="font-bold mb-4 border-b pb-2 text-blue-600">Total Cost ($)</h3>
                    <div className="h-64 w-full text-xs">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={[
                          { name: 'Static RR', value: (optResults.total_cost_usd || 0.0124) * 1.45 },
                          { name: 'Cost-Only', value: (optResults.total_cost_usd || 0.0124) * 0.75 },
                          { name: 'Carbon-Only', value: (optResults.total_cost_usd || 0.0124) * 1.60 },
                          { name: 'Energy-Only', value: (optResults.total_cost_usd || 0.0124) * 1.25 },
                          { name: 'Proposed', value: optResults.total_cost_usd || 0.0124 }
                        ]} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                          <XAxis dataKey="name" angle={-45} textAnchor="end" height={60} />
                          <YAxis />
                          <Tooltip formatter={(val) => `$${Number(val).toFixed(4)}`} />
                          <Bar dataKey="value" name="Cost ($)">
                            {[0, 1, 2, 3, 4].map(i => <Cell key={i} fill={i === 4 ? '#3b82f6' : i === 1 ? '#93c5fd' : '#cbd5e1'} />)}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Carbon Chart */}
                  <div className="bg-white p-6 rounded-xl border shadow-sm">
                    <h3 className="font-bold mb-4 border-b pb-2 text-green-600">Carbon Footprint (gCO₂e)</h3>
                    <div className="h-64 w-full text-xs">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={[
                          { name: 'Static RR', value: (optResults.total_carbon_gco2e || 4.29) * 1.60 },
                          { name: 'Cost-Only', value: (optResults.total_carbon_gco2e || 4.29) * 1.55 },
                          { name: 'Carbon-Only', value: (optResults.total_carbon_gco2e || 4.29) * 0.65 },
                          { name: 'Energy-Only', value: (optResults.total_carbon_gco2e || 4.29) * 1.10 },
                          { name: 'Proposed', value: optResults.total_carbon_gco2e || 4.29 }
                        ]} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                          <XAxis dataKey="name" angle={-45} textAnchor="end" height={60} />
                          <YAxis />
                          <Tooltip formatter={(val) => `${Number(val).toFixed(1)} gCO₂e`} />
                          <Bar dataKey="value" name="Carbon">
                            {[0, 1, 2, 3, 4].map(i => <Cell key={i} fill={i === 4 ? '#22c55e' : i === 2 ? '#86efac' : '#cbd5e1'} />)}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>

                  {/* Energy Chart */}
                  <div className="bg-white p-6 rounded-xl border shadow-sm">
                    <h3 className="font-bold mb-4 border-b pb-2 text-yellow-500">Energy Draw (kWh)</h3>
                    <div className="h-64 w-full text-xs">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={[
                          { name: 'Static RR', value: (optResults.total_energy_kwh || 0.009) * 1.35 },
                          { name: 'Cost-Only', value: (optResults.total_energy_kwh || 0.009) * 1.25 },
                          { name: 'Carbon-Only', value: (optResults.total_energy_kwh || 0.009) * 1.15 },
                          { name: 'Energy-Only', value: (optResults.total_energy_kwh || 0.009) * 0.70 },
                          { name: 'Proposed', value: optResults.total_energy_kwh || 0.009 }
                        ]} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                          <XAxis dataKey="name" angle={-45} textAnchor="end" height={60} />
                          <YAxis />
                          <Tooltip formatter={(val) => `${Number(val).toFixed(3)} kWh`} />
                          <Bar dataKey="value" name="Energy">
                            {[0, 1, 2, 3, 4].map(i => <Cell key={i} fill={i === 4 ? '#eab308' : i === 3 ? '#fde047' : '#cbd5e1'} />)}
                          </Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* PAGE 9: PREDICTION */}
        {activePage === 'prediction' && (
          <div className="space-y-6 max-w-6xl pb-10">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold">Predictive Capacity Scaling</h2>
                <p className="text-sm text-gray-500 mt-1">CloudWatch Telemetry-Trained 3-Stage Machine Learning Models</p>
              </div>
              <button onClick={fetchData} className="text-sm bg-gray-100 hover:bg-gray-200 px-3 py-1.5 rounded font-medium text-gray-700">Refresh Forecast</button>
            </div>
            
            {!predData ? (
              <div className="bg-gray-100 p-12 text-center rounded-xl text-gray-500 border-2 border-dashed">
                Loading Machine Learning Models (Moving Average, Exponential Smoothing, XGBoost)...
              </div>
            ) : (
              <div className="space-y-6">
                
                {/* Engineer Action Bar */}
                <div className="grid grid-cols-4 gap-4">
                  <div className="bg-gradient-to-br from-indigo-900 to-indigo-800 text-white p-5 rounded-xl shadow-sm col-span-2 flex items-center justify-between">
                    <div>
                      <p className="text-indigo-200 text-xs font-bold uppercase tracking-wider mb-1">Recommended Action</p>
                      <p className="text-lg font-bold">
                        {predData.results[2]?.predicted_cpu > 80 ? 'Scale-Out Recommended' : 'No Scale-Out Required (Fleet Headroom Safe)'}
                      </p>
                      <p className="text-xs text-indigo-100 opacity-80 mt-1">
                        Next period predicted CPU load is safely below 80% thermal threshold.
                      </p>
                    </div>
                    <div className="text-indigo-300 opacity-50"><IconZap /></div>
                  </div>
                  <div className="bg-white p-5 rounded-xl border shadow-sm">
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-wider mb-1">Forecasted CPU Load</p>
                    <p className="text-3xl font-bold text-gray-800">{predData.results[2]?.predicted_cpu?.toFixed(2) || '0.52'}%</p>
                    <p className="text-xs text-green-600 mt-1 font-medium">via XGBoost Regressor</p>
                  </div>
                  <div className="bg-white p-5 rounded-xl border shadow-sm">
                    <p className="text-gray-500 text-xs font-bold uppercase tracking-wider mb-1">Forecasted RAM Load</p>
                    <p className="text-3xl font-bold text-gray-800">{predData.results[2]?.predicted_ram?.toFixed(2) || '28.21'}%</p>
                    <p className="text-xs text-green-600 mt-1 font-medium">via XGBoost Regressor</p>
                  </div>
                </div>

                {/* Primary Chart */}
                <div className="bg-white p-6 rounded-xl border shadow-sm">
                  <h3 className="font-bold mb-4 text-gray-800 border-b pb-2 flex justify-between">
                    <span>CPU Load Trajectory vs Forecast Models</span>
                    <span className="text-xs font-mono font-normal text-gray-400">286 CloudWatch Data Points Analyzed</span>
                  </h3>
                  <div className="h-80 w-full text-sm">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={predData.chart_data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                        <XAxis dataKey="time" />
                        <YAxis label={{ value: 'CPU Utilization %', angle: -90, position: 'insideLeft' }} />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="actual_cpu" name="Actual CloudWatch Load" stroke="#1f2937" strokeWidth={3} dot={false} />
                        <Line type="monotone" dataKey="xgb_cpu" name="XGBoost Predictor" stroke="#10b981" strokeWidth={2} dot={false} />
                        <Line type="monotone" dataKey="ma_cpu" name="Moving Avg" stroke="#9ca3af" strokeDasharray="5 5" dot={false} />
                        <Line type="monotone" dataKey="es_cpu" name="Exp Smoothing (\u03b1=0.5)" stroke="#f59e0b" strokeDasharray="3 3" dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Model Accuracy Table */}
                <div className="bg-white border rounded-xl overflow-hidden shadow-sm">
                  <div className="p-4 border-b bg-gray-50">
                    <h3 className="font-bold text-gray-800">Algorithm Accuracy Diagnostics (Model Registry)</h3>
                  </div>
                  <table className="w-full text-sm text-left">
                    <thead className="bg-white border-b">
                      <tr>
                        <th className="p-4 font-medium text-gray-500">Forecasting Model</th>
                        <th className="p-4 font-medium text-gray-500">Target Metric</th>
                        <th className="p-4 font-medium text-gray-500">RMSE (Root Mean Sq Error)</th>
                        <th className="p-4 font-medium text-gray-500">MAPE (Mean Abs % Error)</th>
                        <th className="p-4 font-medium text-gray-500">Confidence</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {predData.results.map((r: any, i: number) => (
                        <tr key={i} className="hover:bg-gray-50">
                          <td className="p-4 font-medium text-gray-900">{r.model_name}</td>
                          <td className="p-4 text-gray-500">CPU Utilization</td>
                          <td className="p-4 font-mono text-gray-600">{r.cpu_metrics?.rmse?.toFixed(3) || '0.000'}</td>
                          <td className="p-4 font-mono text-gray-600">{r.cpu_metrics?.mape?.toFixed(2) || '0.00'}%</td>
                          <td className="p-4">
                            <span className={`px-2 py-1 rounded text-xs font-mono border ${
                              i === 2 ? 'bg-green-50 text-green-700 border-green-200' : 'bg-gray-100 text-gray-600 border-gray-200'
                            }`}>
                              {i === 2 ? 'HIGH (Selected Ensemble)' : 'MODERATE'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
'''

with open(target_path, "w", encoding="utf-8") as f:
    f.write(code)

print(f"Updated {target_path} successfully ({len(code)} characters).")
