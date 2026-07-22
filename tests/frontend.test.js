const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const projectRoot = path.resolve(__dirname, '..');

global.App = {
  data: {},
  searchInput: { value: '' },
};

function load(relativePath) {
  const source = fs.readFileSync(path.join(projectRoot, relativePath), 'utf8');
  vm.runInThisContext(source, { filename: relativePath });
}

load('web/js/utils.js');
load('web/js/views/buildings.js');
load('web/js/views/experts.js');

test('canonicalBuildKey consumes aliases published by the snapshot', () => {
  App.data = {
    schema_version: 1,
    building_key_aliases: {
      oil_factory: 'iron_ore_plant',
      recreation_square: 'plaza',
    },
  };

  assert.equal(canonicalBuildKey('Oil_Factory'), 'iron_ore_plant');
  assert.equal(canonicalBuildKey('recreation_square'), 'plaza');
  assert.equal(canonicalBuildKey('clinic'), 'clinic');
});

test('snapshot freshness reports age and changes during scan', () => {
  const now = Date.parse('2026-07-15T10:00:00Z');
  const aged = getSnapshotFreshness({
    scan_time: '2026-07-15T08:00:00Z',
    metadata: { max_age_hours: 1, stale_at_creation: false },
  }, now);
  const changedDuringScan = getSnapshotFreshness({
    scan_time: '2026-07-15T09:59:00Z',
    metadata: { max_age_hours: 24, stale_at_creation: true },
  }, now);

  assert.equal(aged.status, 'stale');
  assert.match(aged.label, /2 小时/);
  assert.equal(changedDuringScan.status, 'stale');
  assert.match(changedDuringScan.label, /扫描期间/);
  assert.match(formatSnapshotStatus({
    scan_time: '2026-07-15T08:00:00Z',
    scan_time_human: '2026-07-15 16:00:00',
    metadata: { max_age_hours: 1, stale_at_creation: false },
  }, now), /快照: 2026-07-15 16:00:00 · ⚠️ 2 小时/);
});

test('NPC action details include source prefab and build id', () => {
  App.data = {
    schema_version: 1,
    building_key_aliases: {},
    npc_actions: {
      dining_hall: [{
        source_prefab: '厨房_101100001.prefab',
        build_id: '101100001',
        isWork: true,
        steps: [{ aniName: 'stir' }],
      }],
    },
  };

  const html = _renderNpcActions('dining_hall');

  assert.match(html, /厨房_101100001\.prefab/);
  assert.match(html, /101100001/);
  assert.match(html, /stir/);
});

test('building views do not maintain their own alias maps', () => {
  const buildings = fs.readFileSync(
    path.join(projectRoot, 'web/js/views/buildings.js'),
    'utf8',
  );
  const furniture = fs.readFileSync(
    path.join(projectRoot, 'web/js/views/furniture.js'),
    'utf8',
  );

  assert.doesNotMatch(buildings, /FURN_KEY_ALIAS/);
  assert.doesNotMatch(furniture, /KEY_ALIAS_TO_BUILD/);
});

test('expert view renders one card per profession and colors each resource slot', () => {
  App.data = {
    assets: {
      experts: {
        type_count: 1,
        expected_total: 3,
        found_total: 1,
        complete_type_count: 0,
        types: [{
          profession: 'engineer',
          cn_name: '技术员',
          expected_count: 3,
          found_count: 1,
          complete: false,
          completion_percent: 33,
          building_name: '能源中心',
          building_prefab: 'build_city_power_core',
          slots: [
            { index: 1, file_name: 'expert_engineer_01_low.prefab', file: 'Character/Prefab/npc/expert_engineer_01_low.prefab', found: true },
            { index: 2, file_name: 'expert_engineer_02_low.prefab', file: null, found: false },
            { index: 3, file_name: 'expert_engineer_03_low.prefab', file: null, found: false },
          ],
          extra_files: ['Character/Prefab/npc/expert_engineer_04_low.prefab'],
        }],
        unregistered_files: [],
        unexpected_files: [],
      },
    },
  };
  App.searchInput = { value: '' };
  const el = { innerHTML: '' };

  renderExperts(el);

  assert.match(el.innerHTML, /技术员/);
  assert.match(el.innerHTML, /engineer/);
  assert.match(el.innerHTML, /1\/3/);
  assert.match(el.innerHTML, /build_city_power_core/);
  assert.match(el.innerHTML, /额外资源/);
  assert.match(el.innerHTML, /expert_engineer_04_low\.prefab/);
  assert.equal((el.innerHTML.match(/expert-slot found/g) || []).length, 1);
  assert.equal((el.innerHTML.match(/expert-slot missing/g) || []).length, 2);
});
