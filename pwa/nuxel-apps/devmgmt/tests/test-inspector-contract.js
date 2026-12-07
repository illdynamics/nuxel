'use strict';
// Source-contract checks for the DevMgmt inspector + bridge collector.  They
// pin the fixed paths, the "never open device nodes" rule and the RPC
// allowlist so a later edit cannot silently widen the privileged surface.
const assert=require('assert');
const fs=require('fs');
const path=require('path');
const ROOT=path.resolve(__dirname,'../../../..');
const js=fs.readFileSync(path.join(ROOT,'pwa/nuxel-apps/devmgmt/js/hardware-inspector.js'),'utf8');
const api=fs.readFileSync(path.join(ROOT,'services/nuxel-bridge/src/api.py'),'utf8');

assert(js.includes('nuxel.devmgmt-hardware/2'),'inspector accepts only schema v2');
assert(js.includes('PAGE = 4096'),'page size is explicit');
assert(js.includes('function policyOf'),'cpufreq policy resolution present');
assert(js.includes('/sys/class/misc/mali0/device/'),'mali sysfs path used');
assert(js.includes("'Live chain'")||js.includes('Live chain'),'live chain row labels present');
assert(js.includes('redactFields'),'export is redacted');

// bridge: fixed reads only, no path parameter
assert(api.includes('def devmgmt_hardware_snapshot(section):'));
assert(api.includes('if section not in ("cpu", "gpu"):'));
assert(!/open\(\s*params/.test(api),'collector never opens a caller path');
assert(api.includes('"/proc/mfc"'),'MFC inventory path is the proc dir');
assert(!api.includes('open("/dev/video'),'never opens /dev/video*');
assert(!api.includes('open("/dev/fb0'),'never opens /dev/fb0');
assert(/mounted by us|never mounts|Do not mount/.test(api),'debugfs is not mounted');
assert(api.includes("set(params) == {'section'}"),'hardware verb accepts exactly one param');

// lifecycle: one in-flight request, pause when hidden, drop stale responses.
assert(js.includes('if(!visible()||busy)return;'));
assert(js.includes("doc.addEventListener('visibilitychange',changed)"));
assert(js.includes("w.addEventListener('pagehide'"));
assert(js.includes('epoch!==version'),'stale responses are dropped');
console.log('inspector contract assertions passed');
