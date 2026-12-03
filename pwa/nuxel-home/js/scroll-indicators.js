/* A39: lightweight noninteractive, 1 CSS-pixel touch-scroll indicators. */
(function () {
    'use strict';
    let vertical, horizontal, active, raf = 0, hideTimer;
    let verticalStyle = '', horizontalStyle = '';
    const ensure = () => {
        if (vertical) return;
        vertical = document.createElement('div'); horizontal = document.createElement('div');
        vertical.className = 'nuxel-scroll-indicator vertical';
        horizontal.className = 'nuxel-scroll-indicator horizontal';
        vertical.hidden = horizontal.hidden = true;
        document.body.append(vertical, horizontal);
    };
    const hide = () => {
        if (vertical && !vertical.hidden) vertical.hidden = true;
        if (horizontal && !horizontal.hidden) horizontal.hidden = true;
    };
    const update = () => {
        raf = 0;
        const element = active;
        if (!element || !document.body.contains(element)) { hide(); return; }
        ensure();
        // Read all geometry before writing either indicator; avoid forcing a
        // second layout when both axes scroll. Each value is sampled once.
        const box = element.getBoundingClientRect();
        const ch = element.clientHeight, cw = element.clientWidth;
        const sh = element.scrollHeight, sw = element.scrollWidth;
        const sy = element.scrollTop, sx = element.scrollLeft;
        const visibleHeight = Math.min(ch, innerHeight - Math.max(0, box.top));
        const visibleWidth = Math.min(cw, innerWidth - Math.max(0, box.left));
        const vy = sh - ch, vx = sw - cw;
        let v = '', h = '';
        if (vy > 2 && visibleHeight > 0) {
            const height = Math.max(8, Math.floor(visibleHeight * ch / sh));
            v = 'position:fixed;pointer-events:none;width:1px;z-index:120;' +
                'height:' + height + 'px;top:' + (box.top + (visibleHeight - height) * sy / vy) + 'px;left:' + (box.right - 2) + 'px';
        }
        if (vx > 2 && visibleWidth > 0) {
            const width = Math.max(8, Math.floor(visibleWidth * cw / sw));
            h = 'position:fixed;pointer-events:none;height:1px;z-index:120;' +
                'width:' + width + 'px;left:' + (box.left + (visibleWidth - width) * sx / vx) + 'px;top:' + (box.bottom - 2) + 'px';
        }
        // Identical geometry does not need another style/visibility mutation.
        if (v && v !== verticalStyle) { vertical.style.cssText = v; verticalStyle = v; }
        if (h && h !== horizontalStyle) { horizontal.style.cssText = h; horizontalStyle = h; }
        if (vertical.hidden !== !v) vertical.hidden = !v;
        if (horizontal.hidden !== !h) horizontal.hidden = !h;
    };
    function schedule() { if (!raf) raf = requestAnimationFrame(update); }
    document.addEventListener('scroll', event => {
        if (!(event.target instanceof Element)) return;
        active = event.target; schedule();
        clearTimeout(hideTimer);
        hideTimer = setTimeout(() => {
            // A delayed frame or later resize must not resurrect a faded
            // indicator. A new scroll will arm it again.
            active = null;
            hide();
        }, 1400);
    }, {passive:true, capture:true});
    window.addEventListener('resize', () => { if (active) schedule(); }, {passive:true});
})();
