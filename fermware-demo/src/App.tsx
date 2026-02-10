import { useState, useEffect, useCallback, useRef } from 'react';
import { motion } from 'framer-motion';
import { 
  LineChart, 
  Line, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  Legend,
  AreaChart,
  Area
} from 'recharts';
import { 
  Play, 
  Pause, 
  RotateCcw, 
  Thermometer, 
  Droplets,
  Wind,
  Activity,
  Beaker,
  AlertTriangle,
  CheckCircle2,
  Settings,
  TrendingUp
} from 'lucide-react';
import { 
  FermentationState, 
  ControlSetpoints,
  createInitialState,
  createDefaultSetpoints,
  simulateStep
} from './simulator';
import './index.css';

export function formatElapsedTime(hours: number) {
  // Convert via total minutes so we never display "H:60" when rounding.
  const totalMinutes = Math.max(0, Math.round(hours * 60));
  const h = Math.floor(totalMinutes / 60);
  const m = totalMinutes % 60;
  return `${h}:${m.toString().padStart(2, '0')}`;
}

export function buildDemoRequestHref(email: string) {
  const normalizedEmail = email.trim();
  return (
    `mailto:${normalizedEmail}` +
    `?subject=${encodeURIComponent('FermWare Demo Request')}` +
    `&body=${encodeURIComponent(
      [
        'Hi Mike,',
        '',
        'I would like a FermWare demo.',
        '',
        'Company / Lab:',
        'Process (organism + product):',
        'Scale (L):',
        'What are you trying to optimize?',
        '',
        'Best contact info + times:',
        '',
        'Thanks!',
      ].join('\n'),
    )}`
  );
}

export function buildScheduleCallHref(url: string) {
  // Keep this a simple pass-through so we can configure with VITE_CALCOM_URL.
  // (Useful for swapping between cal.com, calendly, or a dedicated landing page.)
  return url.trim();
}

function App() {
  // Create ONE initial state instance so the displayed metrics and charts start in sync.
  const [initialState] = useState<FermentationState>(() => createInitialState());

  const [state, setState] = useState<FermentationState>(initialState);
  const [setpoints, setSetpoints] = useState<ControlSetpoints>(createDefaultSetpoints());
  // Seed charts with the initial state so the UI isn't blank before the first tick.
  const [history, setHistory] = useState<FermentationState[]>(() => [initialState]);
  const [running, setRunning] = useState(false);
  const [speed, setSpeed] = useState(10); // Simulation speed multiplier
  const intervalRef = useRef<number | null>(null);

  const contactEmail =
    (import.meta.env.VITE_DEMO_CONTACT_EMAIL as string | undefined) ??
    'michael.fethe@protelynx.ai';
  const demoRequestHref = buildDemoRequestHref(contactEmail);

  const calcomUrl =
    (import.meta.env.VITE_CALCOM_URL as string | undefined) ??
    'https://cal.com/';
  const scheduleCallHref = buildScheduleCallHref(calcomUrl);

  // Avoid restarting the simulation interval on every setpoint change.
  // (Before: the useEffect depended on `setpoints`, which recreated the interval
  // on every UI tweak; this is noticeable/janky at higher sim speeds.)
  const setpointsRef = useRef<ControlSetpoints>(setpoints);
  useEffect(() => {
    setpointsRef.current = setpoints;
  }, [setpoints]);

  // Simulation loop
  useEffect(() => {
    if (running) {
      intervalRef.current = window.setInterval(() => {
        setState(prev => {
          const sp = setpointsRef.current;
          const next = simulateStep(prev, sp, 0.05);
          setHistory(h => [...h.slice(-500), next]); // Keep last 500 points

          // Auto-induce
          if (next.time >= sp.inductionTime && !sp.induced) {
            setSetpoints(s => ({ ...s, induced: true }));
          }

          return next;
        });
      }, 100 / speed);
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
    };
  }, [running, speed]);

  const reset = useCallback(() => {
    setRunning(false);
    const initial = createInitialState();
    setState(initial);
    setSetpoints(createDefaultSetpoints());
    setHistory([initial]);
  }, []);


  // Alerts based on state
  const alerts: { type: 'warning' | 'danger' | 'info'; message: string }[] = [];
  if (state.dissolvedOxygen < 20) {
    alerts.push({ type: 'danger', message: 'Low dissolved oxygen - oxygen limitation risk!' });
  }
  if (state.glucose < 0.5 && state.feedRate === 0) {
    alerts.push({ type: 'warning', message: 'Glucose depleted - consider starting feed' });
  }
  if (state.acetate > 3) {
    alerts.push({ type: 'warning', message: 'High acetate levels - may inhibit growth' });
  }
  if (setpoints.induced && state.productTiter > 0) {
    alerts.push({ type: 'info', message: `Induction active - Product: ${state.productTiter.toFixed(2)} g/L` });
  }

  return (
    <div className="min-h-screen bg-[#0a0f1a] text-white">
      {/* Header */}
      <header className="border-b border-gray-800 bg-[#0a0f1a]/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-lg bg-gradient-to-br from-emerald-500 to-cyan-500 flex items-center justify-center">
              <Beaker className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold">FermWare</h1>
              <p className="text-xs text-gray-400">E. coli Fed-Batch Simulator</p>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            <a
              href={demoRequestHref}
              className="hidden sm:inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/10 transition"
            >
              Request a Demo
            </a>
            <a
              href={scheduleCallHref}
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-500 text-white hover:bg-emerald-600 transition"
            >
              Schedule a Call
            </a>
            <div className="text-right">
              <p className="text-sm text-gray-400">Elapsed Time</p>
              <p className="text-2xl font-mono font-bold text-emerald-400">
                {formatElapsedTime(state.time)} h
              </p>
            </div>
            
            <div className="flex gap-2">
              <button
                onClick={() => setRunning(!running)}
                className={`px-4 py-2 rounded-lg flex items-center gap-2 font-medium transition-all ${
                  running 
                    ? 'bg-yellow-500/20 text-yellow-400 hover:bg-yellow-500/30' 
                    : 'bg-emerald-500 text-white hover:bg-emerald-600'
                }`}
              >
                {running ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                {running ? 'Pause' : 'Start'}
              </button>
              <button
                onClick={reset}
                className="px-4 py-2 rounded-lg bg-gray-700 hover:bg-gray-600 flex items-center gap-2"
              >
                <RotateCcw className="h-4 w-4" />
                Reset
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {/* Alerts */}
        {alerts.length > 0 && (
          <div className="flex gap-4 overflow-x-auto pb-2">
            {alerts.map((alert, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: -10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg whitespace-nowrap ${
                  alert.type === 'danger' ? 'bg-red-500/20 text-red-400' :
                  alert.type === 'warning' ? 'bg-yellow-500/20 text-yellow-400' :
                  'bg-blue-500/20 text-blue-400'
                }`}
              >
                {alert.type === 'danger' ? <AlertTriangle className="h-4 w-4" /> :
                 alert.type === 'warning' ? <AlertTriangle className="h-4 w-4" /> :
                 <CheckCircle2 className="h-4 w-4" />}
                {alert.message}
              </motion.div>
            ))}
          </div>
        )}

        {/* Key Metrics */}
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-8 gap-4">
          <MetricCard 
            icon={Thermometer} 
            label="Temperature" 
            value={state.temperature.toFixed(1)} 
            unit="°C"
            color="text-orange-400"
            setpoint={setpoints.temperatureSetpoint}
          />
          <MetricCard 
            icon={Droplets} 
            label="pH" 
            value={state.pH.toFixed(2)} 
            unit=""
            color="text-purple-400"
            setpoint={setpoints.pHSetpoint}
          />
          <MetricCard 
            icon={Wind} 
            label="DO" 
            value={state.dissolvedOxygen.toFixed(1)} 
            unit="%"
            color="text-cyan-400"
            setpoint={setpoints.doSetpoint}
            warning={state.dissolvedOxygen < 20}
          />
          <MetricCard 
            icon={Activity} 
            label="Agitation" 
            value={state.agitation.toFixed(0)} 
            unit="RPM"
            color="text-blue-400"
          />
          <MetricCard 
            icon={TrendingUp} 
            label="Biomass" 
            value={state.biomass.toFixed(2)} 
            unit="g/L"
            color="text-emerald-400"
          />
          <MetricCard 
            icon={Beaker} 
            label="Glucose" 
            value={state.glucose.toFixed(2)} 
            unit="g/L"
            color="text-yellow-400"
            warning={state.glucose < 1}
          />
          <MetricCard 
            icon={Beaker} 
            label="Acetate" 
            value={state.acetate.toFixed(2)} 
            unit="g/L"
            color="text-red-400"
            warning={state.acetate > 3}
          />
          <MetricCard 
            icon={Beaker} 
            label="Product" 
            value={state.productTiter.toFixed(2)} 
            unit="g/L"
            color="text-pink-400"
          />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Process Variables */}
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Activity className="h-5 w-5 text-emerald-400" />
              Process Variables
            </h3>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis 
                    dataKey="time" 
                    tickFormatter={(v) => v.toFixed(1)}
                    stroke="#9ca3af"
                  />
                  <YAxis yAxisId="left" stroke="#9ca3af" />
                  <YAxis yAxisId="right" orientation="right" stroke="#9ca3af" />
                  <Tooltip 
                    contentStyle={{ 
                      background: '#1f2937', 
                      border: '1px solid #374151',
                      borderRadius: '8px'
                    }}
                  />
                  <Legend />
                  <Line 
                    yAxisId="left"
                    type="monotone" 
                    dataKey="temperature" 
                    stroke="#f97316" 
                    dot={false}
                    name="Temp (°C)"
                  />
                  <Line 
                    yAxisId="left"
                    type="monotone" 
                    dataKey="pH" 
                    stroke="#a855f7" 
                    dot={false}
                    name="pH"
                  />
                  <Line 
                    yAxisId="right"
                    type="monotone" 
                    dataKey="dissolvedOxygen" 
                    stroke="#06b6d4" 
                    dot={false}
                    name="DO (%)"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Growth & Substrate */}
          <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-emerald-400" />
              Growth & Substrate
            </h3>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
                  <XAxis 
                    dataKey="time" 
                    tickFormatter={(v) => v.toFixed(1)}
                    stroke="#9ca3af"
                  />
                  <YAxis stroke="#9ca3af" />
                  <Tooltip 
                    contentStyle={{ 
                      background: '#1f2937', 
                      border: '1px solid #374151',
                      borderRadius: '8px'
                    }}
                  />
                  <Legend />
                  <Area 
                    type="monotone" 
                    dataKey="biomass" 
                    stroke="#10b981" 
                    fill="#10b981"
                    fillOpacity={0.3}
                    name="Biomass (g/L)"
                  />
                  <Area 
                    type="monotone" 
                    dataKey="glucose" 
                    stroke="#eab308" 
                    fill="#eab308"
                    fillOpacity={0.3}
                    name="Glucose (g/L)"
                  />
                  <Area 
                    type="monotone" 
                    dataKey="productTiter" 
                    stroke="#ec4899" 
                    fill="#ec4899"
                    fillOpacity={0.3}
                    name="Product (g/L)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Controls */}
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Settings className="h-5 w-5 text-emerald-400" />
            Control Setpoints
          </h3>
          <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-6">
            <ControlInput
              label="Temperature (°C)"
              value={setpoints.temperatureSetpoint}
              onChange={(v) => setSetpoints(s => ({ ...s, temperatureSetpoint: v }))}
              min={25}
              max={42}
              step={0.5}
            />
            <ControlInput
              label="pH Setpoint"
              value={setpoints.pHSetpoint}
              onChange={(v) => setSetpoints(s => ({ ...s, pHSetpoint: v }))}
              min={6.0}
              max={8.0}
              step={0.1}
            />
            <ControlInput
              label="DO Setpoint (%)"
              value={setpoints.doSetpoint}
              onChange={(v) => setSetpoints(s => ({ ...s, doSetpoint: v }))}
              min={10}
              max={80}
              step={5}
            />
            <ControlInput
              label="Induction Time (h)"
              value={setpoints.inductionTime}
              onChange={(v) => setSetpoints(s => ({ ...s, inductionTime: v }))}
              min={4}
              max={20}
              step={1}
            />
            <div>
              <label className="text-sm text-gray-400 block mb-2">Feeding Strategy</label>
              <select
                value={setpoints.feedingStrategy}
                onChange={(e) => setSetpoints(s => ({ 
                  ...s, 
                  feedingStrategy: e.target.value as 'batch' | 'fed-batch' | 'exponential' 
                }))}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white"
              >
                <option value="batch">Batch</option>
                <option value="fed-batch">Fed-Batch</option>
                <option value="exponential">Exponential</option>
              </select>
            </div>
            <div>
              <label className="text-sm text-gray-400 block mb-2">Simulation Speed</label>
              <select
                value={speed}
                onChange={(e) => setSpeed(Number(e.target.value))}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white"
              >
                <option value={1}>1x (Real-time)</option>
                <option value={5}>5x</option>
                <option value={10}>10x</option>
                <option value={20}>20x</option>
                <option value={50}>50x (Fast)</option>
              </select>
            </div>
          </div>
          
          {/* Status indicators */}
          <div className="flex gap-4 mt-6 pt-6 border-t border-gray-800">
            <div className={`flex items-center gap-2 px-3 py-1 rounded-full text-sm ${
              setpoints.induced 
                ? 'bg-pink-500/20 text-pink-400' 
                : 'bg-gray-700 text-gray-400'
            }`}>
              <div className={`h-2 w-2 rounded-full ${setpoints.induced ? 'bg-pink-400 animate-pulse' : 'bg-gray-500'}`} />
              {setpoints.induced ? 'Induction Active' : 'Pre-Induction'}
            </div>
            <div className={`flex items-center gap-2 px-3 py-1 rounded-full text-sm ${
              state.feedRate > 0 
                ? 'bg-blue-500/20 text-blue-400' 
                : 'bg-gray-700 text-gray-400'
            }`}>
              <div className={`h-2 w-2 rounded-full ${state.feedRate > 0 ? 'bg-blue-400 animate-pulse' : 'bg-gray-500'}`} />
              {state.feedRate > 0 ? `Feeding: ${state.feedRate.toFixed(1)} g/h` : 'No Feed'}
            </div>
            <div className="flex items-center gap-2 px-3 py-1 rounded-full text-sm bg-gray-700 text-gray-400">
              Volume: {state.volume.toFixed(2)} L
            </div>
          </div>
        </div>

        {/* Footer */}
        <footer className="text-center text-gray-500 text-sm py-8">
          <p>FermWare Demo — E. coli Fed-Batch Fermentation Simulator</p>
          <p className="mt-1">Realistic Monod kinetics with overflow metabolism, DO control, and IPTG induction</p>
          <p className="mt-3">
            <a
              className="text-emerald-300 hover:text-emerald-200 underline underline-offset-4"
              href={demoRequestHref}
            >
              Want this for your bioprocess? Request a demo.
            </a>
          </p>
        </footer>
      </main>
    </div>
  );
}

// Metric Card Component
function MetricCard({ 
  icon: Icon, 
  label, 
  value, 
  unit, 
  color,
  setpoint,
  warning 
}: { 
  icon: React.ElementType;
  label: string;
  value: string;
  unit: string;
  color: string;
  setpoint?: number;
  warning?: boolean;
}) {
  return (
    <motion.div 
      className={`bg-gray-900 rounded-xl border p-4 ${
        warning ? 'border-red-500/50 bg-red-500/5' : 'border-gray-800'
      }`}
      animate={warning ? { scale: [1, 1.02, 1] } : {}}
      transition={{ repeat: warning ? Infinity : 0, duration: 1 }}
    >
      <div className="flex items-center gap-2 mb-2">
        <Icon className={`h-4 w-4 ${color}`} />
        <span className="text-xs text-gray-400">{label}</span>
      </div>
      <div className="flex items-baseline gap-1">
        <span className={`text-2xl font-bold font-mono ${color}`}>{value}</span>
        <span className="text-sm text-gray-500">{unit}</span>
      </div>
      {setpoint !== undefined && (
        <div className="text-xs text-gray-500 mt-1">
          SP: {setpoint}
        </div>
      )}
    </motion.div>
  );
}

// Control Input Component
function ControlInput({
  label,
  value,
  onChange,
  min,
  max,
  step
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
  min: number;
  max: number;
  step: number;
}) {
  return (
    <div>
      <label className="text-sm text-gray-400 block mb-2">{label}</label>
      <input
        type="number"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        min={min}
        max={max}
        step={step}
        className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white"
      />
      <input
        type="range"
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        min={min}
        max={max}
        step={step}
        className="w-full mt-2 accent-emerald-500"
      />
    </div>
  );
}

export default App;
