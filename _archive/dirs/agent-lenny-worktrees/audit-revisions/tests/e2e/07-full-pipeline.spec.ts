import { test, expect } from '@playwright/test';

const BASE = process.env.E2E_BASE_URL || 'https://buildbid.app';

// ─── Voice Estimate E2E ──────────────────────────────────────────────────────

test.describe('Voice-to-Estimate E2E', () => {
  test('Simple sewer estimate', async ({ request }) => {
    const res = await request.post(`${BASE}/api/voice-estimate`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        text: '200 linear feet of 8 inch sewer pipe at 6 foot depth, 4 manholes, 500 cubic yards bulk excavation',
        location: 'Indianapolis, IN',
        markup: 28,
      },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.estimateId).toBeTruthy();
    expect(data.total).toBeGreaterThan(10000);
    expect(data.lineItems).toBeGreaterThan(0);
    expect(data.status).toBe('complete');
  }, { timeout: 120000 });

  test('Water main estimate', async ({ request }) => {
    const res = await request.post(`${BASE}/api/voice-estimate`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        text: '100ft water main 8 inch DIP, 2 fire hydrants, 500 LF trench excavation',
        location: 'Indianapolis, IN',
        markup: 25,
      },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.total).toBeGreaterThan(5000);
    expect(data.lineItems).toBeGreaterThan(0);
  }, { timeout: 120000 });

  test('Commercial site work estimate', async ({ request }) => {
    const res = await request.post(`${BASE}/api/voice-estimate`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        text: 'Creek Park sewer: 3274 LF 8-inch PVC sewer pipe, 26 precast 48-inch manholes at $6900 each, 850 LF jack and bore 24-inch casing at $300/LF, 4500 LF bedding stone, trench excavation 3274 LF, bypass pumping $35000, CCTV testing 4474 LF, mobilization $45000',
        location: 'Indianapolis, IN',
        markup: 28,
      },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.total).toBeGreaterThan(500000);
    expect(data.lineItems).toBeGreaterThan(3);
  }, { timeout: 120000 });

  test('Rejects empty input', async ({ request }) => {
    const res = await request.post(`${BASE}/api/voice-estimate`, {
      headers: { 'Content-Type': 'application/json' },
      data: {},
    });
    expect(res.status()).toBe(400);
  });
});

// ─── RFI Generator E2E ──────────────────────────────────────────────────────

test.describe('RFI Generator E2E', () => {
  test('Spec contradiction RFI', async ({ request }) => {
    const res = await request.post(`${BASE}/api/rfi`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        conflict_type: 'SPEC_CONTRADICTION',
        item_description: 'Cast-in-place concrete footings',
        blueprint_ref: 'S-101',
        spec_ref: 'Section 03300',
        project_name: 'Creek Park Subdivision',
      },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.rfi || data.subject).toBeTruthy();
  });

  test('NIC risk RFI', async ({ request }) => {
    const res = await request.post(`${BASE}/api/rfi`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        conflict_type: 'NIC_RISK',
        item_description: 'HVAC ductwork installation',
        blueprint_ref: 'M-201',
        spec_ref: 'Section 23000',
        project_name: 'Test Project',
      },
    });
    expect(res.ok()).toBeTruthy();
  });
});

// ─── NIC Scanner E2E ────────────────────────────────────────────────────────

test.describe('NIC Scanner E2E', () => {
  test('Detects exclusion patterns', async ({ request }) => {
    const res = await request.post(`${BASE}/api/nic-scan`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        text_blocks: [
          'HVAC system by others',
          'Future parking structure NIC',
          'Owner to provide IT cabling',
          'Concrete work included in scope',
        ],
      },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    const findings = data.findings || data.gaps || [];
    expect(findings.length).toBeGreaterThanOrEqual(2);
  });
});

// ─── Text-to-3D E2E ────────────────────────────────────────────────────────

test.describe('Text to 3D Floor Plan E2E', () => {
  test('Generates floor plan', async ({ request }) => {
    const res = await request.post(`${BASE}/api/vision/text-to-plan`, {
      headers: { 'Content-Type': 'application/json' },
      data: {
        description: '2 bedroom apartment, 900 sqft, open kitchen, 1 bathroom',
      },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.walls).toBeTruthy();
    expect(data.walls.length).toBeGreaterThan(3);
    expect(data.rooms).toBeTruthy();
    expect(data.rooms.length).toBeGreaterThan(0);
  }, { timeout: 120000 });
});

// ─── Demo Estimate E2E ──────────────────────────────────────────────────────

test.describe('Demo Estimate E2E', () => {
  test('Creates demo with commercial pricing', async ({ request }) => {
    const res = await request.post(`${BASE}/api/demo`, {
      headers: { 'Content-Type': 'application/json' },
    });
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.estimateId).toBeTruthy();
  });
});

// ─── Bid Outcome E2E ────────────────────────────────────────────────────────

test.describe('Bid Outcomes E2E', () => {
  test('Returns stats', async ({ request }) => {
    const res = await request.get(`${BASE}/api/bid-outcome`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(typeof data.total).toBe('number');
  });
});

// ─── Health Check E2E ───────────────────────────────────────────────────────

test.describe('Health E2E', () => {
  test('Health endpoint', async ({ request }) => {
    const res = await request.get(`${BASE}/api/health`);
    expect(res.ok()).toBeTruthy();
    const data = await res.json();
    expect(data.status).toBe('ok');
  });
});
