import { test, expect } from '@playwright/test';

test('generate mission and update 3D selection', async ({ page }) => {
  await page.route('**/missions', async (route) => {
    await route.fulfill({ status: 200, contentType: 'application/json', body: '[]' });
  });

  await page.route('**/generate', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        mission_id: 'mission-test-1',
        mission: {
          object_type: 'drone',
          description: 'Mission test',
          constraints: [{ name: 'payload_kg', target: 2 }],
          priorities: ['autonomy'],
        },
        designs: [
          {
            parameters: { num_rotors: 4, prop_diameter_inch: 10, battery_wh: 320, frame_mass_kg: 1.1 },
            performance: { feasible: true, flight_time_min: 29, total_mass_kg: 3.8, power_required_w: 520, thrust_required_n: 37.5 },
          },
          {
            parameters: { num_rotors: 6, prop_diameter_inch: 12, battery_wh: 420, frame_mass_kg: 1.3 },
            performance: { feasible: true, flight_time_min: 34, total_mass_kg: 4.6, power_required_w: 610, thrust_required_n: 45.1 },
          },
        ],
        latency_sec: 1.2,
      }),
    });
  });

  await page.goto('/');
  await page.getByRole('button', { name: 'Générer designs' }).click();

  await expect(page.getByText('Autonomie: 29.0 min')).toBeVisible();
  await page.getByRole('button', { name: '6 rotors / 12"' }).click();
  await expect(page.getByText('Autonomie: 34.0 min')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Download STL' }).first()).toBeVisible();
});
