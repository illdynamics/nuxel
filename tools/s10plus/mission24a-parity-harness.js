#!/usr/bin/env node
/* M24A GTK/PWA parity harness: dumps JS-side capability resolution results
 * as JSON for comparison against the Python loader. Usage:
 *   node mission24a-parity-harness.js <capability-model.json> */
const fs = require('fs');
const path = require('path');
eval(fs.readFileSync(path.join(__dirname, '../../pwa/nuxel-apps/camera-gallery/js/capability-model.js'), 'utf8'));
const modelPath = process.argv[2];
const data = JSON.parse(fs.readFileSync(modelPath, 'utf8'));
const m = new NuxelCapabilityModel.CapabilityModel(data);
const ROLES = ['rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux'];
const out = { modes: m.data.modes.length, profiles: {}, availability: {}, options: {} };
for (const gateState of [{ rear_main_60: false, maximum_modes: false },
                         { rear_main_60: true, maximum_modes: true }]) {
    const key = JSON.stringify(gateState);
    out.profiles[key] = {};
    for (const role of ROLES) {
        out.profiles[key][role] = {};
        for (const name of NuxelCapabilityModel.PROFILE_NAMES) {
            try {
                const r = m.resolveProfile(role, name, gateState);
                out.profiles[key][role][name] = {
                    preview: r.preview && r.preview.id, photo: r.photo && r.photo.id,
                    video: r.video && r.video.id, fallbacks_used: r.fallbacks_used, gated: r.gated,
                };
            } catch (exc) {
                out.profiles[key][role][name] = { error: String(exc.reason || exc.message || exc) };
            }
        }
        for (const kind of ['preview', 'photo', 'video']) {
            const opts = m.streamOptions(role, kind, gateState);
            out.options[`${key}|${role}|${kind}`] = opts.map((o) => o.id);
        }
    }
}
out.mirror_defaults = {};
for (const role of ROLES) out.mirror_defaults[role] = m.mirrorDefaults(role);
process.stdout.write(JSON.stringify(out));
