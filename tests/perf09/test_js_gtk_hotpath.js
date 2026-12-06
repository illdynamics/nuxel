// PERF09: exercise actual JS methods using a small DOM-free harness.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const root = path.join(__dirname, '../..');
const read = p => fs.readFileSync(path.join(root, p), 'utf8');
const home = 'pwa/nuxel-home/';
const sandbox = { console, document: { addEventListener() {} } };
sandbox.window = sandbox;
vm.createContext(sandbox);
vm.runInContext(read(home + 'js/apps.js') + '\nthis.Registry = AppRegistry;', sandbox);
vm.runInContext(read(home + 'js/launcher.js') + '\nthis.LauncherClass = Launcher;', sandbox);
vm.runInContext(read(home + 'js/search.js') + '\nthis.SearchClass = SearchManager;', sandbox);

// Compare exact legacy sorting/matching, including equal names and dynamic apps.
const reg = Object.create(sandbox.Registry.prototype);
const app = (id, name, description, category) => ({ id, name, description, category });
reg.apps = new Map([
 ['b', app('b', 'Beta', 'Alpha helper', 'Tools')],
 ['a', app('a', 'Alpha', 'BETA helper', 'Tools')],
 ['a2', app('a2', 'Alpha', 'Same name', 'Other')],
 ['x', app('x', 'Example', 'A+B utility', 'Tools')]
]);
reg.userApps = new Map([['a3', app('a3', 'Alpha', 'Installed', 'Other')]]);
function legacy(query) {
 const q = query.toLowerCase().trim();
 if (!q) return [];
 return [...reg.apps.values(), ...reg.userApps.values()].sort((a,b) => a.name.localeCompare(b.name))
   .filter(a => a.name.toLowerCase().includes(q) || a.description.toLowerCase().includes(q) || a.category.toLowerCase().includes(q))
   .map(a => ({...a, matchType:a.name.toLowerCase().includes(q) ? 'name' : 'description'}))
   .sort((a,b) => (a.matchType === 'name' ? 0 : 1) - (b.matchType === 'name' ? 0 : 1) || a.name.localeCompare(b.name));
}
for (const q of ['', '  ALPHA  ', 'beta', 'tools', 'a', 'a+b', 'missing']) {
 assert.strictEqual(JSON.stringify(reg.searchApps(q)), JSON.stringify(legacy(q)), q);
}
reg.getAllApps = () => { throw Error('unnecessary registry sort'); };
assert.strictEqual(reg.searchApps('alpha').length, 4);

// The same global regex must highlight every field and occurrence.
const search = Object.create(sandbox.SearchClass.prototype);
const regex = /(a\+b)/gi;
assert.strictEqual(search._highlightMatch('A+B then a+b', regex),
 '<span class="highlight-match">A+B</span> then <span class="highlight-match">a+b</span>');
assert.strictEqual(search._highlightMatch('no match', regex), 'no match');
assert.strictEqual(search._highlightMatch('a+b', regex), '<span class="highlight-match">a+b</span>');
assert.strictEqual(regex.lastIndex, 0);

// Drive the real _renderAll and real _renderAppGrid on an empty page.
const launcher = Object.create(sandbox.LauncherClass.prototype);
let renders = 0;
sandbox.NuxelWidgets = { renderPage(page) { assert.strictEqual(page, 0); renders++; } };
Object.assign(launcher, {
 appList: { children: [], style: {}, hidden: false },
 drawerList: { hidden: true }, drawerOpen: false, currentPage: 0,
 settings: { gridColumns: 4, gridRows: 5 },
 _renderDock() {}, _settleIcons() {}, _ensureLayout() {}, _pageCount() {return 1;},
 _pageEntries() {return [];}, _renderDrawerApps() {}, _updatePageDots() {}
});
launcher._renderAll(); assert.strictEqual(renders, 1);
launcher.drawerOpen = true;
launcher._renderAll(); assert.strictEqual(renders, 2);
launcher.appList = null;
launcher._renderAll(); assert.strictEqual(renders, 3);

// Unchanged CSS positions should not cause another pair of assignments.
let writes = 0;
const style = new Proxy({}, {set(obj,key,value) {writes++; obj[key] = value; return true;}});
const entity = {x: 0, y: 1, w: 1, h: 2};
launcher.desktopLayout = {entity() {return entity;}};
launcher._renderGridPosition({style}, 'one'); assert.strictEqual(writes, 2);
launcher._renderGridPosition({style}, 'one'); assert.strictEqual(writes, 2);
entity.x = 2;
launcher._renderGridPosition({style}, 'one'); assert.strictEqual(writes, 3);
assert.strictEqual(style.gridColumn, '3 / span 1');

const manifest = JSON.parse(read(home + 'manifest.json'));
assert.ok(read(home + 'sw.js').includes("const CACHE_VERSION = '" + manifest.nuxel.cache_version + "'"));
const osVersion = read('VERSION').trim().match(/^v?(\d+)\.(\d+)\.(\d+)/);
assert.ok(osVersion);
assert.ok(manifest.nuxel.cache_version.startsWith('v' + osVersion.slice(1).join('') + '-'));

// Native source contract, not a substitute for a GTK build or phone test.
const native = read('shell/nuxel-shell/nuxel-messages/main.c');
const start = native.indexOf('on_recipient_pick_clicked(GtkWidget *button, gpointer user_data)\n{');
assert.ok(start >= 0);
const body = native.slice(start, native.indexOf('\n}\n', start));
const block = body.indexOf('g_signal_handlers_block_by_func');
const clear = body.indexOf('gtk_editable_set_text');
const unblock = body.indexOf('g_signal_handlers_unblock_by_func');
const focus = body.indexOf('gtk_widget_grab_focus');
const draw = body.indexOf('show_recipient_picker(app);');
assert.ok(block >= 0 && block < clear && clear < unblock && unblock < focus && focus < draw);
assert.strictEqual((body.match(/G_CALLBACK\(on_contact_search_changed\), app/g) || []).length, 2);
assert.strictEqual((body.match(/show_recipient_picker\(app\);/g) || []).length, 1);
console.log('PASS PERF09 search parity, highlight reuse, widget dispatch, CSS dedup, cache and GTK source contract');
