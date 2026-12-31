/* Mission 24A — shared capability model consumer for Nuxel Camera PWA.
 *
 * One authoritative runtime capability model (schema v2) serves GTK Camera,
 * this PWA and the trusted bridge. The bundled js/capability-model.json is a
 * byte-identical copy of configs/nuxel/camera/capability-model.json; at
 * runtime the live model may also come from the bridge RPC verb
 * camera.capabilities (NUXEL_CAMERA_CAPABILITY_MODEL path). No separate JS
 * hardware capability inventory exists: every resolution, FPS and profile
 * decision resolves through this module against that single document.
 */
(function (global) {
    'use strict';

    const SCHEMA = 2;
    const ROLES = ['rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux'];
    const PROFILE_NAMES = ['balanced', 'performance', 'maximum_quality',
                           'high_resolution_video', 'slow_motion', 'low_power',
                           'pro_custom'];

    class CapabilityError extends Error {}
    class ProfileUnavailable extends Error {
        constructor(reason) { super(reason); this.name = 'ProfileUnavailable'; this.reason = reason; }
    }

    class CapabilityModel {
        constructor(data) {
            if (!data || typeof data !== 'object' || data.schema !== SCHEMA) {
                throw new CapabilityError('capability model schema mismatch');
            }
            for (const key of ['sensors', 'modes', 'profiles', 'mirroring']) {
                if (!(key in data)) throw new CapabilityError(`missing ${key}`);
            }
            this.data = data;
            this.modesById = Object.create(null);
            const ids = new Set();
            for (const m of data.modes) {
                if (ids.has(m.id)) throw new CapabilityError(`duplicate mode ${m.id}`);
                ids.add(m.id);
                this.modesById[m.id] = m;
                if (m.production_exposed && m.stream_state !== 'STREAM_ORDINARY') {
                    throw new CapabilityError(`${m.id} exposed but not STREAM_ORDINARY`);
                }
            }
        }

        mode(id) {
            const m = this.modesById[id];
            if (!m) throw new CapabilityError(`unknown mode ${id}`);
            return m;
        }

        sensors() { return this.data.sensors; }

        roles() {
            const out = {};
            for (const [sid, info] of Object.entries(this.data.sensors)) out[sid] = info.role;
            return out;
        }

        modes(role) {
            return role ? this.data.modes.filter((m) => m.role === role) : this.data.modes.slice();
        }

        isExposed(modeId, gates) {
            const m = this.mode(modeId);
            if (m.production_exposed) return true;
            const gate = m.gated_by;
            if (!gate) return false;
            return Boolean((gates || {})[gate]);
        }

        selectableModes(role, gates) {
            return this.modes(role).filter((m) => this.isExposed(m.id, gates));
        }

        resolveProfile(role, name, gates) {
            if (!PROFILE_NAMES.includes(name)) throw new ProfileUnavailable(`unknown profile ${name}`);
            const prof = this.data.profiles[name];
            if (name === 'pro_custom') {
                return { profile: name, preview: null, photo: null, video: null,
                         fallbacks_used: [], gated: [], selectable: this.selectableModes(role, gates) };
            }
            const spec = prof.roles[role];
            if (!spec) throw new ProfileUnavailable(`${prof.label} has no configuration for ${role}`);
            const result = { profile: name, fallbacks_used: [], gated: [] };
            for (const kind of ['preview', 'photo', 'video']) {
                const chain = [spec[kind]];
                if (spec['fallback_' + kind]) chain.push(spec['fallback_' + kind]);
                let chosen = null;
                let used = chain[0];
                for (const cand of chain) {
                    const m = this.mode(cand); // fail closed on unknown ids
                    if (this.isExposed(cand, gates)) { chosen = m; used = cand; break; }
                }
                if (!chosen) {
                    throw new ProfileUnavailable(
                        `${prof.label} on ${role}: no available ${kind} mode (${chain.join(' -> ')} gated/unqualified)`);
                }
                if (used !== spec[kind]) result.fallbacks_used.push(`${spec[kind]}->${chosen.id}`);
                if (chosen.gated_by) result.gated.push(chosen.id);
                if (name === 'slow_motion' && (kind === 'preview' || kind === 'video') &&
                    (chosen.native_sensor_fps || 0) < 60.0) {
                    throw new ProfileUnavailable(
                        `${prof.label} on ${role}: no >=60 fps high-speed native mode available for ${kind}` +
                        ` (best fallback ${chosen.id} @ ${(chosen.native_sensor_fps || 0).toFixed(1)} fps;` +
                        ` gated rows need maximum_modes arming and M24B physical qualification)`);
                }
                result[kind] = chosen;
            }
            return result;
        }

        profileAvailability(role, gates) {
            const out = {};
            for (const name of PROFILE_NAMES) {
                try { this.resolveProfile(role, name, gates); out[name] = { available: true, reason: null }; }
                catch (exc) { out[name] = { available: false, reason: String(exc.message || exc) }; }
            }
            return out;
        }

        streamOptions(role, kind, gates) {
            const opts = [];
            for (const m of this.selectableModes(role, gates)) {
                const caps = m.capabilities;
                if (kind === 'preview' && !caps.preview) continue;
                if (kind === 'video' && !caps.video) continue;
                opts.push({ id: m.id, resolution: m.resolution, width: m.width, height: m.height,
                            fps: m.native_sensor_fps, gated_by: m.gated_by || null });
            }
            return opts.sort((a, b) => (b.width * b.height - a.width * a.height) || ((b.fps || 0) - (a.fps || 0)));
        }

        roleLabel(role) {
            const interfaces = this.data.interfaces || {};
            const optical = this.data.optical_evidence || {};
            if (role === 'front_main') return 'Front 1×';
            if (role === 'front_aux') {
                const opt = interfaces.front_aux || {};
                const wide = opt.wide_label_enabled === true && optical.wide_label_enabled === true &&
                    ['VERIFIED_PHYSICAL_PAIR', 'VERIFIED_SAME_POSITION_HORIZONTAL'].includes(optical.wider_than_front_main);
                return wide ? 'Front Wide' : (opt.auxiliary_label || 'Front auxiliary');
            }
            const match = Object.values(this.data.sensors || {}).find((s) => s.role === role);
            return match ? match.label : role;
        }

        mirrorSupport() { return Object.assign({}, this.data.mirroring.supported); }

        mirrorDefaults(role) {
            const d = this.data.mirroring.defaults;
            if (!d[role]) throw new CapabilityError(`unknown role ${role}`);
            return Object.assign({}, d[role]);
        }
    }

    async function loadModel(url) {
        const target = url || 'js/capability-model.json';
        const resp = await fetch(target, { cache: 'no-cache' });
        if (!resp.ok) throw new CapabilityError(`capability model fetch failed: ${resp.status}`);
        return new CapabilityModel(await resp.json());
    }

    global.NuxelCapabilityModel = { CapabilityModel, ProfileUnavailable, CapabilityError, ROLES, PROFILE_NAMES, loadModel };
})(typeof window !== 'undefined' ? window : globalThis);
