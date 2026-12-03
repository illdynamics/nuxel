'use strict';
// PERF-06 ABOX keepawake ordering regression.
// Asserts the radio daemon (radiod) is NOT ordered After the ABOX audio-DSP
// keep-awake pin at boot; the pin serves only the audio stack, and radiod's
// CP/SIPC/LTE/IMS readiness must proceed in parallel. Also asserts the audio
// session still IS ordered After keepawake (the pin is a real audio prerequisite)
// and that a mutation reintroducing the redundant edge is detected.
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const root = path.resolve(__dirname, '../..');
const keepawakeUnit = fs.readFileSync(path.join(root,
  'services/nuxel-s10/systemd/nuxel-abox-keepawake.service'), 'utf8');
const keepawakeScript = fs.readFileSync(path.join(root,
  'services/nuxel-s10/bin/nuxel-abox-keepawake.sh'), 'utf8');
const radiodUnit = fs.readFileSync(path.join(root,
  'tools/s10plus/s5000ap-05/nuxel-radiod.service'), 'utf8');

// Parse only directive lines (non-comment, non-blank) so explanatory comments
// that merely mention the edge do not count as declaring it.
function directiveValues(unit, key) {
  return unit.split('\n')
    .filter(l => l && !l.trimStart().startsWith('#') && !l.trimStart().startsWith(';'))
    .filter(l => l.trimStart().startsWith(key + '='))
    .map(l => l.slice(l.indexOf('=') + 1).trim());
}

function check(unit, script, radiod) {
  const errors = [];
  const has = (ok, msg) => { if (!ok) errors.push(msg); };

  const before = directiveValues(unit, 'Before').join(' ');
  has(before.includes('nuxel-audio-session.service'),
    'keepawake retains Before=nuxel-audio-session.service (audio pin prerequisite)');
  has(!before.includes('nuxel-radiod.service'),
    'keepawake Before= must not name nuxel-radiod.service (redundant radio serialization)');

  const after = directiveValues(unit, 'After').join(' ');
  has(after.includes('local-fs.target'), 'keepawake retains After=local-fs.target');

  has(/^Type=oneshot$/m.test(unit), 'keepawake remains a oneshot (single bounded pin)');
  has(/^RemainAfterExit=yes$/m.test(unit), 'keepawake remains sticky after the pin');
  const install = directiveValues(unit, 'WantedBy').join(' ');
  has(install.includes('multi-user.target'), 'keepawake remains wanted by multi-user.target');

  const radiodAfter = directiveValues(radiod, 'After').join(' ');
  has(!radiodAfter.includes('nuxel-abox-keepawake.service'),
    'radiod canonical unit must not declare After=nuxel-abox-keepawake.service');

  has(/abox-rdma\/power\/control/.test(script), 'keepawake script pins abox-rdma (data path)');
  has(/abox-effect\/power\/control/.test(script), 'keepawake script pins abox-effect (data path)');

  return errors;
}

const errors = check(keepawakeUnit, keepawakeScript, radiodUnit);
assert.deepEqual(errors, []);
console.log('PASS: keepawake ordering checks - audio retained, redundant radio edge absent');

// Negative mutation: reintroduce the redundant edge on the real directive line.
const mutated = keepawakeUnit.replace(/^Before=nuxel-audio-session\.service$/m,
  'Before=nuxel-audio-session.service nuxel-radiod.service');
const mutErrors = check(mutated, keepawakeScript, radiodUnit);
assert.ok(mutErrors.some(e => /radiod/.test(e)),
  'mutation reintroducing Before=nuxel-radiod.service must be detected');
console.log('PASS: mutation guard detects reintroduced redundant radio ordering edge');
