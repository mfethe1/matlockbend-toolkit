// E. coli Fermentation Kinetics Simulator
// Simulates a typical fed-batch E. coli fermentation for recombinant protein production

export interface FermentationState {
  time: number; // hours
  temperature: number; // °C
  pH: number;
  dissolvedOxygen: number; // % saturation
  agitation: number; // RPM
  airflow: number; // L/min
  biomass: number; // g/L (OD600 * factor)
  glucose: number; // g/L
  acetate: number; // g/L
  productTiter: number; // g/L
  feedRate: number; // g/h
  volume: number; // L
  oxygenUptakeRate: number; // mmol/L/h
  carbonDioxideEvolution: number; // mmol/L/h
  respiratoryQuotient: number;
}

export interface ControlSetpoints {
  temperatureSetpoint: number;
  pHSetpoint: number;
  doSetpoint: number;
  agitationMin: number;
  agitationMax: number;
  feedingStrategy: 'batch' | 'fed-batch' | 'exponential';
  inductionTime: number; // hours
  induced: boolean;
}

export type Rng = () => number;

// Monod kinetics parameters for E. coli
const KINETICS = {
  muMax: 0.7, // Maximum specific growth rate (1/h)
  Ks: 0.1, // Substrate saturation constant (g/L)
  Ki: 50, // Substrate inhibition constant (g/L)
  Yxs: 0.5, // Yield coefficient (g biomass / g glucose)
  Yps: 0.15, // Product yield (g product / g glucose)
  ms: 0.02, // Maintenance coefficient (g glucose / g biomass / h)
  kLa: 200, // Oxygen transfer coefficient (1/h)
  O2Sat: 7.5, // Oxygen saturation (mg/L)
  qO2Max: 15, // Max specific oxygen uptake (mmol/g/h)
  acetateToxicity: 5, // g/L where growth inhibition starts
  optimalTemp: 37, // °C
  tempSensitivity: 0.1, // Growth reduction per °C deviation
  optimalPH: 7.0,
  pHSensitivity: 0.2,
};

export function createInitialState(): FermentationState {
  return {
    time: 0,
    temperature: 37.0,
    pH: 7.0,
    dissolvedOxygen: 100,
    agitation: 400,
    airflow: 2.0,
    biomass: 0.5, // Initial inoculum
    glucose: 20, // Initial batch glucose
    acetate: 0,
    productTiter: 0,
    feedRate: 0,
    volume: 5.0, // L
    oxygenUptakeRate: 0,
    carbonDioxideEvolution: 0,
    respiratoryQuotient: 1.0,
  };
}

export function createDefaultSetpoints(): ControlSetpoints {
  return {
    temperatureSetpoint: 37.0,
    pHSetpoint: 7.0,
    doSetpoint: 30,
    agitationMin: 200,
    agitationMax: 1000,
    feedingStrategy: 'fed-batch',
    inductionTime: 8, // Induce at OD ~10
    induced: false,
  };
}

// Temperature effect on growth
function temperatureEffect(temp: number): number {
  const deviation = Math.abs(temp - KINETICS.optimalTemp);
  return Math.max(0, 1 - KINETICS.tempSensitivity * deviation);
}

// pH effect on growth
function pHEffect(pH: number): number {
  const deviation = Math.abs(pH - KINETICS.optimalPH);
  return Math.max(0, 1 - KINETICS.pHSensitivity * deviation);
}

// Acetate inhibition
function acetateInhibition(acetate: number): number {
  if (acetate < KINETICS.acetateToxicity) return 1;
  return Math.max(0, 1 - (acetate - KINETICS.acetateToxicity) * 0.1);
}

// Calculate specific growth rate using Monod with inhibition
function calculateMu(state: FermentationState, setpoints: ControlSetpoints): number {
  const { glucose, acetate, temperature, pH, dissolvedOxygen } = state;

  // Monod with substrate inhibition
  const substrateEffect = glucose / (KINETICS.Ks + glucose + (glucose * glucose) / KINETICS.Ki);

  // Environmental effects
  const tempEff = temperatureEffect(temperature);
  const pHEff = pHEffect(pH);
  const acetateEff = acetateInhibition(acetate);
  const oxygenLimitation = dissolvedOxygen > 10 ? 1 : dissolvedOxygen / 10;

  // Post-induction growth reduction (treat as induced once we cross inductionTime)
  const induced = setpoints.induced || state.time >= setpoints.inductionTime;
  const inductionPenalty = induced ? 0.3 : 1.0;

  return (
    KINETICS.muMax * substrateEffect * tempEff * pHEff * acetateEff * oxygenLimitation * inductionPenalty
  );
}

// Calculate feed rate based on strategy
function calculateFeedRate(state: FermentationState, setpoints: ControlSetpoints): number {
  if (setpoints.feedingStrategy === 'batch') return 0;

  // Start feeding when glucose drops below 5 g/L
  if (state.glucose > 5) return 0;

  const { biomass, volume } = state;

  if (setpoints.feedingStrategy === 'exponential') {
    // Exponential feeding to maintain constant mu
    const targetMu = 0.2; // Reduced growth rate for fed-batch
    return (targetMu / KINETICS.Yxs + KINETICS.ms) * biomass * volume;
  }

  // Linear fed-batch
  const baseFeed = 5 + state.time * 0.5; // Ramp up over time
  return Math.min(baseFeed, 50); // Cap at 50 g/h
}

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

// Simulate one time step
export function simulateStep(
  state: FermentationState,
  setpoints: ControlSetpoints,
  dt: number = 0.05, // hours
  rng: Rng = Math.random
): FermentationState {
  const mu = calculateMu(state, setpoints);
  const feedRate = calculateFeedRate(state, setpoints);

  // Biomass growth
  const dX = mu * state.biomass * dt;
  const newBiomass = state.biomass + dX;

  // Glucose consumption (growth + maintenance + overflow)
  const glucoseForGrowth = dX / KINETICS.Yxs;
  const glucoseForMaintenance = KINETICS.ms * state.biomass * dt;
  const glucoseFromFeed = (feedRate * dt) / state.volume;

  const newGlucose = Math.max(0, state.glucose - glucoseForGrowth - glucoseForMaintenance + glucoseFromFeed);

  // Acetate production (overflow metabolism when glucose > 1 g/L and high growth)
  let newAcetate = state.acetate;
  if (state.glucose > 1 && mu > 0.4) {
    newAcetate += 0.1 * dX; // Acetate overflow
  } else if (state.glucose < 0.5) {
    // Acetate consumption when glucose limited
    newAcetate = Math.max(0, newAcetate - 0.05 * state.biomass * dt);
  }

  // Product formation (only after induction)
  let newProduct = state.productTiter;
  const induced = setpoints.induced || state.time >= setpoints.inductionTime;
  if (induced) {
    const qp = 0.05 * (1 - newProduct / 10); // Product formation with feedback inhibition
    newProduct += qp * state.biomass * dt;
  }

  // Oxygen dynamics
  const oxygenConsumption = KINETICS.qO2Max * state.biomass * (mu / KINETICS.muMax);
  const oxygenTransfer = KINETICS.kLa * (100 - state.dissolvedOxygen) / 100;

  // DO control via agitation cascade
  let newAgitation = state.agitation;
  if (state.dissolvedOxygen < setpoints.doSetpoint - 5) {
    newAgitation = Math.min(setpoints.agitationMax, state.agitation + 20);
  } else if (state.dissolvedOxygen > setpoints.doSetpoint + 10) {
    newAgitation = Math.max(setpoints.agitationMin, state.agitation - 10);
  }

  // Agitation affects kLa
  const kLaActual = KINETICS.kLa * (newAgitation / 400);
  const newDO =
    state.dissolvedOxygen +
    (oxygenTransfer * (kLaActual / KINETICS.kLa) - oxygenConsumption * 0.5) * dt;

  // Temperature control (simple first-order response)
  const newTemp = state.temperature + (setpoints.temperatureSetpoint - state.temperature) * 0.1;

  // pH drift (acidification from growth, base addition)
  let newPH = state.pH - 0.01 * dX; // Growth causes acidification
  newPH = newPH + (setpoints.pHSetpoint - newPH) * 0.2; // pH control

  // Volume increase from feeding
  const newVolume = state.volume + (feedRate * dt) / 500; // 500 g/L feed concentration

  // OUR and CER calculations
  // oxygenConsumption is already in mmol/L/h (qO2Max is mmol/g/h and biomass is g/L)
  const OUR = oxygenConsumption;
  const CER = OUR * (0.9 + rng() * 0.2); // RQ around 1

  return {
    time: state.time + dt,
    // Keep temperature in a physically plausible range even with measurement noise
    temperature: clamp(newTemp + (rng() - 0.5) * 0.1, 20, 45), // Add noise
    pH: clamp(newPH + (rng() - 0.5) * 0.02, 6, 8),
    dissolvedOxygen: clamp(newDO + (rng() - 0.5) * 2, 0, 100),
    agitation: newAgitation,
    airflow: state.airflow,
    biomass: newBiomass,
    glucose: newGlucose,
    acetate: newAcetate,
    productTiter: newProduct,
    feedRate: feedRate,
    volume: newVolume,
    oxygenUptakeRate: OUR,
    carbonDioxideEvolution: CER,
    // Avoid distorting RQ at low OUR; only guard the true divide-by-zero case
    respiratoryQuotient: OUR > 1e-9 ? CER / OUR : 0,
  };
}

// Generate a realistic batch profile
export function generateBatchProfile(
  duration: number = 24, // hours
  setpoints: ControlSetpoints = createDefaultSetpoints(),
  rng: Rng = Math.random
): FermentationState[] {
  // IMPORTANT: do not mutate the caller's setpoints (use a local copy)
  const sp: ControlSetpoints = { ...setpoints };

  const history: FermentationState[] = [];
  let state = createInitialState();

  const dt = 0.1; // 6-minute intervals

  while (state.time < duration) {
    history.push({ ...state });
    state = simulateStep(state, sp, dt, rng);

    // Check for induction
    if (state.time >= sp.inductionTime) {
      sp.induced = true;
    }
  }

  return history;
}
