import {expect,test} from '@playwright/test';
test('Pyodide transit matrix returns BLS and recovery results',async({page})=>{
 await page.goto('/'); await page.getByRole('button',{name:/RUN 45 CASE MATRIX/}).click();
 await expect(page.getByText(/\d+(\.\d+)?% \(45\)/)).toBeVisible({timeout:100_000});
 await expect(page.getByText('INDEPENDENT-SEED RECOVERY TABLE')).toBeVisible();
 await expect(page.locator('.js-plotly-plot').first()).toBeVisible();
});
test('reaction wheel propagation renders 3D vehicle and telemetry',async({page})=>{
 await page.goto('/'); await page.getByRole('button',{name:'ADCS / DIGITAL TWIN'}).click();
 await expect(page.getByText(/PID integral Ki/)).toBeVisible();
 await expect(page.locator('.threeCanvas canvas')).toBeVisible({timeout:30_000});
 await page.getByLabel('Failed reaction wheel').selectOption('2');
 await page.getByRole('button',{name:/RUN ATTITUDE SIMULATION/}).click();
 await expect(page.getByText(/\d+\.\d+°/).last()).toBeVisible({timeout:100_000});
 await expect(page.getByText(/Disabled wheel axes 2/)).toBeVisible();
 await expect(page.locator('.js-plotly-plot').first()).toBeVisible();
});
test('orbit and power module executes Python budget',async({page})=>{
 await page.goto('/'); await page.getByRole('button',{name:'ORBIT & POWER'}).click();
 await expect(page.getByLabel('Sun beta angle')).toBeVisible();
 await page.getByRole('button',{name:/RUN ORBIT & POWER CASE/}).click();
 await expect(page.getByText(/\d+\.\d m\/s/)).toBeVisible({timeout:100_000});
 await expect(page.getByText('GEOMETRIC ECLIPSE',{exact:true})).toBeVisible();
 await expect(page.getByText(/ENERGY (POSITIVE|DEFICIT)/)).toBeVisible();
});
test('telemetry integrity rejects corruption and compares lossless codecs',async({page})=>{
 await page.goto('/'); await page.getByRole('button',{name:'TELEMETRY / COMPRESSION'}).click();
 await page.getByRole('button',{name:/RUN INTEGRITY/}).click();
 await expect(page.getByText('DETECTED')).toBeVisible({timeout:60_000});
 await expect(page.getByText('LOSSLESS ZLIB RATIO')).toBeVisible();
 await expect(page.locator('.js-plotly-plot')).toBeVisible();
});
test('Lean theorem viewer only lists verified source propositions',async({page})=>{
 await page.goto('/'); await page.getByRole('button',{name:/MATH \/ FORMAL/}).click();
 await expect(page.getByText('LEAN BUILD VERIFIED').first()).toBeVisible();
 await expect(page.getByText('kepler_period_squared')).toBeVisible();
 await expect(page.getByText('positive_le_dvd_factorial')).toBeVisible();
});
test('installed workbench reruns the Python engine with network disabled',async({page})=>{
 await page.goto('/');
 await expect(page.getByRole('navigation',{name:'Mission systems'})).toBeVisible();
 const manifest=await page.request.get('/manifest.webmanifest');
 expect(manifest.ok()).toBeTruthy();
 await page.getByRole('button',{name:/RUN 45 CASE MATRIX/}).click();
 await expect(page.getByText(/\d+(\.\d+)?% \(45\)/)).toBeVisible({timeout:120_000});
 await page.evaluate(async()=>{await navigator.serviceWorker.ready});
 await page.reload();
 await page.waitForFunction(()=>!!navigator.serviceWorker.controller,{timeout:30_000});
 await page.context().setOffline(true);
 await page.getByRole('button',{name:/RUN 45 CASE MATRIX/}).click();
 await expect(page.getByText(/\d+(\.\d+)?% \(45\)/)).toBeVisible({timeout:120_000});
 await expect(page.getByText(/OFFLINE · CACHE READY/)).toBeVisible();
});


